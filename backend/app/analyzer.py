"""Scoring engine — calculates investment rating for each NFT gift."""

import json
import logging
from datetime import datetime, timezone
from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import async_session
from app.models import Gift, ModelInfo, AnalysisResult, CollectionInfo
from app.harmony import harmony_score, harmony_from_palette

logger = logging.getLogger(__name__)


async def update_collection_floors_from_listings():
    """Derive each collection's floor from the cheapest on-sale listing.

    Works without the /collections API (which needs a token) — volume and
    previous-day floor still come from the API when available.
    """
    async with async_session() as session:
        rows = (
            await session.execute(
                select(Gift.collection_name, func.min(Gift.sale_price_ton))
                .where(Gift.is_on_sale == True, Gift.sale_price_ton > 0)
                .group_by(Gift.collection_name)
            )
        ).all()
        existing = {
            c.name: c for c in (await session.execute(select(CollectionInfo))).scalars()
        }
        for name, floor_ton in rows:
            if not name or not floor_ton:
                continue
            row = existing.get(name)
            if row:
                row.floor_ton = floor_ton  # cheapest current listing
            else:
                session.add(CollectionInfo(name=name, floor_ton=floor_ton))
        await session.commit()
        logger.info(f"Collection floors updated from listings: {len(rows)} collections")

# ──────────────────────────────────────────────
# Recommendation tiers.
#
# The MRKT market is efficient (listings of the same model span ~4-5%), so the
# absolute ТЗ thresholds (BUY >= 85) never trigger — everything would be SKIP.
# Instead we rank each gift by score *relative to the current on-sale set*:
#   BUY   = top BUY_PCT of scores   (and at least BUY_MIN quality)
#   WATCH = top WATCH_PCT of scores (and at least WATCH_MIN quality)
#   SKIP  = the rest
# This self-adjusts to the market and always surfaces the best current lots.
# Tune these constants to taste.
# ──────────────────────────────────────────────
# Stricter tiers — the previous ones flooded WATCH with low-quality lots.
BUY_PCT = 0.003
WATCH_PCT = 0.02
BUY_MIN = 50.0
WATCH_MIN = 45.0

# ──────────────────────────────────────────────
# Beautiful number patterns — checks apply to the WHOLE number, not substrings.
# ──────────────────────────────────────────────
ROUND_NUMBERS = {1000, 2000, 5000, 10000, 50000, 100000}
SPECIAL_NUMBERS = {1, 7, 13, 42, 69, 100, 777, 1234, 4321, 6969, 7777, 8888, 9999}


def _is_full_sequence(s: str) -> bool:
    """Whole string is a consecutive run, e.g. 1234, 3456, 9876."""
    if len(s) < 3:
        return False
    diffs = {int(s[i + 1]) - int(s[i]) for i in range(len(s) - 1)}
    return diffs == {1} or diffs == {-1}


def is_beautiful_number(n: int) -> bool:
    """Check if the NFT number is 'beautiful' (repdigit, sequence, palindrome, special)."""
    s = str(n)
    if n in SPECIAL_NUMBERS or n in ROUND_NUMBERS:
        return True
    if len(s) >= 3 and len(set(s)) == 1:          # 111, 1111, 22222 (repdigit)
        return True
    if _is_full_sequence(s):                        # 1234, 4321, 3456...
        return True
    if len(s) >= 3 and s == s[::-1]:                # palindrome: 121, 13531, 45654
        return True
    return False


# ──────────────────────────────────────────────
# Score calculators
# ──────────────────────────────────────────────

def calc_price_score(sale_price_ton: float, floor_price_ton: float) -> tuple[float, float]:
    """Calculate price score (max 40) and discount percentage."""
    if floor_price_ton <= 0 or sale_price_ton <= 0:
        return 5.0, 0.0

    discount = ((floor_price_ton - sale_price_ton) / floor_price_ton) * 100
    discount = max(discount, 0)  # no negative discount

    if discount > 50:
        score = 40.0
    elif discount >= 30:
        score = 30.0
    elif discount >= 10:
        score = 15.0
    else:
        score = 5.0

    return score, round(discount, 1)


def calc_model_rarity_score(rarity_per_mille: int | None) -> float:
    """Calculate model rarity score (max 25)."""
    if rarity_per_mille is None:
        return 5.0
    if rarity_per_mille <= 3:
        return 25.0
    if rarity_per_mille <= 5:
        return 20.0
    if rarity_per_mille <= 10:
        return 15.0
    return 5.0


def calc_backdrop_score(rarity_per_mille: int | None) -> float:
    """Calculate backdrop rarity score (max 15)."""
    if rarity_per_mille is None:
        return 5.0
    if rarity_per_mille <= 10:
        return 15.0
    if rarity_per_mille <= 15:
        return 10.0
    return 5.0


def calc_symbol_score(rarity_per_mille: int | None) -> float:
    """Calculate symbol rarity score (max 10)."""
    if rarity_per_mille is None:
        return 3.0
    if rarity_per_mille <= 10:
        return 10.0
    if rarity_per_mille <= 20:
        return 7.0
    return 3.0


def calc_number_score(number: int) -> float:
    """Calculate NFT number bonus (max 10)."""
    if is_beautiful_number(number):
        return 10.0
    if number < 1000:
        return 10.0
    if number < 5000:
        return 5.0
    return 0.0


def calc_visual_harmony(
    model_rarity: int | None,
    backdrop_rarity: int | None,
    symbol_rarity: int | None,
) -> float:
    """Basic visual harmony heuristic (max 10). Full AI version coming soon."""
    vals = [v for v in [model_rarity, backdrop_rarity, symbol_rarity] if v is not None]
    if len(vals) < 2:
        return 5.0
    # Harmony = all components in similar rarity tier = high harmony
    avg = sum(vals) / len(vals)
    spread = max(vals) - min(vals)
    if spread <= 3:
        return 9.0
    if spread <= 7:
        return 7.0
    if spread <= 15:
        return 5.0
    return 3.0


def build_reasons(
    price_score: float,
    discount: float,
    model_rarity: int | None,
    backdrop_rarity: int | None,
    number: int,
) -> list[str]:
    """Build human-readable reason list for recommendation."""
    reasons = []
    if discount > 30:
        reasons.append(f"💰 Цена на {discount:.0f}% ниже floor")
    if model_rarity is not None and model_rarity <= 5:
        reasons.append("⭐ Редкая модель")
    if backdrop_rarity is not None and backdrop_rarity <= 10:
        reasons.append("🎨 Редкий фон")
    if is_beautiful_number(number):
        reasons.append(f"🔢 Красивый номер #{number}")
    elif number < 1000:
        reasons.append(f"🔢 Маленький номер #{number}")
    return reasons


# ──────────────────────────────────────────────
# Main analyzer
# ──────────────────────────────────────────────

class Analyzer:
    """Analyzes gifts and produces investment scores."""

    async def analyze_all(self):
        """Re-analyze all gifts currently on sale."""
        logger.info("Starting analysis cycle...")
        await update_collection_floors_from_listings()
        async with async_session() as session:
            # Load all on-sale gifts
            result = await session.execute(
                select(Gift).where(Gift.is_on_sale == True)
            )
            gifts = result.scalars().all()
            logger.info(f"Analyzing {len(gifts)} gifts on sale")

            # Load model floor prices
            model_result = await session.execute(select(ModelInfo))
            models_map: dict[str, ModelInfo] = {}
            for m in model_result.scalars():
                key = f"{m.collection_name}::{m.model_name}"
                models_map[key] = m

            # Clear old analysis results and recompute
            await session.execute(delete(AnalysisResult))

            # Pass 1 — compute all component scores.
            computed: list[dict] = []
            for gift in gifts:
                model_key = f"{gift.collection_name}::{gift.model_name}"
                model_info = models_map.get(model_key)
                floor_ton = model_info.floor_price_ton if model_info else 0.0
                model_rarity = gift.model_rarity_per_mille
                if model_info and model_rarity is None:
                    model_rarity = model_info.rarity_per_mille

                price_score, discount = calc_price_score(gift.sale_price_ton, floor_ton)
                rarity_score = calc_model_rarity_score(model_rarity)
                backdrop_score = calc_backdrop_score(gift.backdrop_rarity_per_mille)
                symbol_score = calc_symbol_score(gift.symbol_rarity_per_mille)
                number_score = calc_number_score(gift.number)

                # Real color harmony: does the backdrop match the model's colors?
                # Separate dimension (filter/sort) — NOT part of the 100-pt total.
                # Prefer palette (tonal coverage → monochrome-aware); fall back to
                # single dominant color if no palette cached yet.
                palette_json = model_info.palette if model_info else ""
                if palette_json:
                    try:
                        palette = json.loads(palette_json)
                    except Exception:
                        palette = []
                    visual, harmony_label = harmony_from_palette(
                        palette, gift.backdrop_center_color, gift.backdrop_edge_color
                    )
                else:
                    dominant = model_info.dominant_color if model_info else None
                    visual, harmony_label = harmony_score(
                        dominant, gift.backdrop_center_color, gift.backdrop_edge_color
                    )

                total = price_score + rarity_score + backdrop_score + symbol_score + number_score

                computed.append({
                    "gift": gift,
                    "model_rarity": model_rarity,
                    "price_score": price_score,
                    "rarity_score": rarity_score,
                    "backdrop_score": backdrop_score,
                    "symbol_score": symbol_score,
                    "number_score": number_score,
                    "visual": visual,
                    "harmony_label": harmony_label,
                    "discount": discount,
                    "total": total,
                })

            # Determine relative (percentile) cutoffs over the current market.
            buy_cut, watch_cut = self._percentile_cutoffs([c["total"] for c in computed])

            # Pass 2 — assign recommendation + persist.
            for c in computed:
                total = c["total"]
                if total >= buy_cut and total >= BUY_MIN:
                    rec = "BUY"
                elif total >= watch_cut and total >= WATCH_MIN:
                    rec = "WATCH"
                else:
                    rec = "SKIP"

                gift = c["gift"]
                reasons = build_reasons(
                    c["price_score"], c["discount"], c["model_rarity"],
                    gift.backdrop_rarity_per_mille, gift.number,
                )
                if c["visual"] >= 7.5:
                    reasons.append(f"🎨 Фон гармонирует с моделью ({c['harmony_label']})")

                session.add(AnalysisResult(
                    gift_id=gift.gift_id,
                    score_total=total,
                    price_score=c["price_score"],
                    rarity_score=c["rarity_score"],
                    backdrop_score=c["backdrop_score"],
                    symbol_score=c["symbol_score"],
                    number_score=c["number_score"],
                    visual_harmony_score=c["visual"],
                    discount_percent=c["discount"],
                    is_beautiful_number=is_beautiful_number(gift.number),
                    recommendation=rec,
                    reasons=json.dumps(reasons, ensure_ascii=False),
                ))

            await session.commit()
            logger.info(
                f"Analysis complete: {len(gifts)} gifts scored "
                f"(BUY cut={buy_cut:.0f}, WATCH cut={watch_cut:.0f})"
            )

    @staticmethod
    def _percentile_cutoffs(totals: list[float]) -> tuple[float, float]:
        """Return (buy_cut, watch_cut) score thresholds from the score distribution."""
        if not totals:
            return (BUY_MIN, WATCH_MIN)
        ordered = sorted(totals, reverse=True)
        n = len(ordered)
        buy_cut = ordered[min(n - 1, int(BUY_PCT * n))]
        watch_cut = ordered[min(n - 1, int(WATCH_PCT * n))]
        return (buy_cut, watch_cut)
