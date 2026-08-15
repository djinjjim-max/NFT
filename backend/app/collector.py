"""Data collector — fetches data from MRKT API and stores in database."""

import asyncio
import json
import logging
from datetime import datetime, timezone
import httpx
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import async_session
from app.models import Gift, ModelInfo, Backdrop, PriceHistory, CollectionInfo
from app.mrkt_client import MRKTClient, MRKTAuth
from app.harmony import extract_dominant_color, extract_palette

logger = logging.getLogger(__name__)

NANO = 1_000_000_000  # 1 TON = 1e9 nanoTON
CDN_BASE = "https://cdn.tgmrkt.io"


def nano_to_ton(nano: int | None) -> float:
    """Convert nanoTON to TON (None → 0.0)."""
    if not nano:
        return 0.0
    return round(nano / NANO, 4)


def cdn_url(key: str | None) -> str:
    """Build a full CDN URL from a MRKT storage key."""
    if not key:
        return ""
    return f"{CDN_BASE}/{key.lstrip('/')}"


def int_to_hex_color(value: int | None) -> str:
    """Convert MRKT's decimal RGB int (e.g. 8753139) into '#rrggbb'."""
    if value is None:
        return ""
    try:
        return "#" + format(int(value) & 0xFFFFFF, "06x")
    except (TypeError, ValueError):
        return ""


def map_gift_data(g: dict) -> dict:
    """Map a raw MRKT saling gift into our Gift column dict (excludes gift_id)."""
    sale_price_nano = g.get("salePrice", 0)
    return dict(
        collection_name=g.get("collectionName", g.get("collectionTitle", "")),
        title=g.get("title", g.get("name", "")),
        number=g.get("number", 0),
        image_url=cdn_url(g.get("modelStickerThumbnailKey")),
        model_name=g.get("modelName", ""),
        model_rarity_per_mille=g.get("modelRarityPerMille"),
        symbol_name=g.get("symbolName", ""),
        symbol_rarity_per_mille=g.get("symbolRarityPerMille"),
        symbol_image_url=cdn_url(g.get("symbolStickerThumbnailKey")),
        backdrop_name=g.get("backdropName", ""),
        backdrop_rarity_per_mille=g.get("backdropRarityPerMille"),
        backdrop_center_color=int_to_hex_color(g.get("backdropColorsCenterColor")),
        backdrop_edge_color=int_to_hex_color(g.get("backdropColorsEdgeColor")),
        backdrop_symbol_color=int_to_hex_color(g.get("backdropColorsSymbolColor")),
        sale_price_nano=sale_price_nano,
        sale_price_ton=nano_to_ton(sale_price_nano),
        sale_price_without_fee=g.get("salePriceWithoutFee", 0),
        sales_count=g.get("salesCount", 0),
        is_on_sale=True,
        updated_at=datetime.now(timezone.utc),
    )


class Collector:
    """Collects NFT data from MRKT API and stores in SQLite."""

    def __init__(self, auth: MRKTAuth):
        self.auth = auth

    async def run_full_collection(self):
        """Run a complete data collection cycle."""
        if not self.auth.has_credentials:
            logger.warning("No MRKT credentials (MRKT_INIT_DATA or MRKT_TOKEN). Skipping collection.")
            return

        logger.info("Starting data collection cycle...")
        try:
            async with MRKTClient(self.auth) as client:
                # 1) Collections list — needed to batch model queries + floor/volume.
                collection_names: list[str] = []
                try:
                    collections = await client.get_collections()
                    collection_names = [
                        c.get("name") or c.get("collectionName") or c.get("title") or ""
                        for c in collections
                    ]
                    collection_names = [n for n in collection_names if n]
                    logger.info(f"Found {len(collection_names)} collections")
                    await self._store_collections(collections)
                except Exception as e:
                    logger.warning(f"Collections fetch failed: {e}")

                # 2) Models — batch by 10 to stay under MRKT's payload limit.
                await self._collect_models(client, collection_names)

                # 3) Backdrops (optional — endpoint may 404)
                try:
                    await self._collect_backdrops(client)
                except Exception as e:
                    logger.warning(f"Backdrops fetch skipped: {e}")

                # 4) Gifts on sale — paginate everything.
                await self._collect_gifts(client, [])

            # 5) Enrich models with dominant colors for harmony scoring.
            await self._enrich_harmony_colors()

            logger.info("Collection cycle completed successfully.")
        except Exception as e:
            logger.error(f"Collection failed: {e}", exc_info=True)

    async def _store_collections(self, collections: list[dict]):
        """Upsert per-collection floor price + 24h volume."""
        try:
            async with async_session() as session:
                for c in collections:
                    name = c.get("name") or c.get("title") or c.get("collectionName")
                    if not name:
                        continue
                    floor_nano = c.get("floorPriceNanoTons") or 0
                    prev_nano = c.get("previousDayFloorPriceNanoTons") or 0
                    vol_nano = c.get("volume") or 0
                    row = (
                        await session.execute(
                            select(CollectionInfo).where(CollectionInfo.name == name)
                        )
                    ).scalar_one_or_none()
                    if row:
                        row.floor_nano = floor_nano
                        row.floor_ton = nano_to_ton(floor_nano)
                        row.prev_day_floor_ton = nano_to_ton(prev_nano)
                        row.volume_ton = nano_to_ton(vol_nano)
                    else:
                        session.add(CollectionInfo(
                            name=name,
                            floor_nano=floor_nano,
                            floor_ton=nano_to_ton(floor_nano),
                            prev_day_floor_ton=nano_to_ton(prev_nano),
                            volume_ton=nano_to_ton(vol_nano),
                        ))
                await session.commit()
            logger.info(f"Stored {len(collections)} collection floor/volume rows")
        except Exception as e:
            logger.error(f"Collection info store failed: {e}", exc_info=True)

    async def _collect_models(self, client: MRKTClient, collection_names: list[str]):
        """Fetch and store model rarity + floor prices. Batched to survive payload limits."""
        try:
            models_data: list[dict] = []
            batch_size = 10
            for i in range(0, len(collection_names), batch_size):
                chunk = collection_names[i : i + batch_size]
                try:
                    part = await client.get_models(chunk)
                    models_data.extend(part)
                except Exception as e:
                    logger.warning(f"Models batch {i//batch_size} failed: {e}")
            if not models_data:
                logger.warning("No models fetched — floor prices will be missing.")
                return
            async with async_session() as session:
                for m in models_data:
                    col_name = m.get("collectionName", "") or ""
                    mod_name = m.get("modelName", "") or ""
                    rarity = m.get("rarityPerMille", 0) or 0
                    floor_nano = m.get("floorPriceNanoTons") or 0
                    if not col_name or not mod_name:
                        continue

                    # Upsert model info
                    existing = await session.execute(
                        select(ModelInfo).where(
                            ModelInfo.collection_name == col_name,
                            ModelInfo.model_name == mod_name,
                        )
                    )
                    model_row = existing.scalar_one_or_none()

                    if model_row:
                        model_row.rarity_per_mille = rarity
                        model_row.floor_price_nano = floor_nano
                        model_row.floor_price_ton = nano_to_ton(floor_nano)
                        model_row.updated_at = datetime.now(timezone.utc)
                    else:
                        session.add(ModelInfo(
                            collection_name=col_name,
                            model_name=mod_name,
                            rarity_per_mille=rarity,
                            floor_price_nano=floor_nano,
                            floor_price_ton=nano_to_ton(floor_nano),
                        ))
                await session.commit()
            logger.info(f"Stored {len(models_data)} models")
        except Exception as e:
            logger.error(f"Models collection failed: {e}", exc_info=True)

    async def _collect_backdrops(self, client: MRKTClient):
        """Fetch and store backdrop data."""
        try:
            backdrops_data = await client.get_backdrops()
            async with async_session() as session:
                for b in backdrops_data:
                    name = b.get("name", "")
                    rarity = b.get("rarity", b.get("rarityPerMille", 0))
                    color_c = b.get("colorCenter", b.get("color_center", None))
                    color_e = b.get("colorEdge", b.get("color_edge", None))

                    existing = await session.execute(
                        select(Backdrop).where(Backdrop.name == name)
                    )
                    row = existing.scalar_one_or_none()
                    if row:
                        row.rarity_per_mille = rarity
                        row.color_center = color_c
                        row.color_edge = color_e
                    else:
                        session.add(Backdrop(
                            name=name,
                            rarity_per_mille=rarity,
                            color_center=color_c,
                            color_edge=color_e,
                        ))
                await session.commit()
            logger.info(f"Stored {len(backdrops_data)} backdrops")
        except Exception as e:
            logger.error(f"Backdrops collection failed: {e}", exc_info=True)

    async def _collect_gifts(self, client: MRKTClient, collection_names: list[str]):
        """Fetch all gifts on sale and upsert into database."""
        try:
            from app.config import settings
            all_gifts = await client.get_all_gifts_on_sale(
                collection_names, max_pages=settings.COLLECT_MAX_PAGES
            )
            logger.info(f"Fetched {len(all_gifts)} gifts from API")

            seen_gift_ids = set()
            async with async_session() as session:
                for g in all_gifts:
                    gid = g.get("id", "")
                    if not gid:
                        continue
                    seen_gift_ids.add(gid)

                    sale_price_nano = g.get("salePrice", 0)

                    existing = await session.execute(
                        select(Gift).where(Gift.gift_id == gid)
                    )
                    gift_row = existing.scalar_one_or_none()

                    gift_data = map_gift_data(g)

                    price_changed = True
                    if gift_row:
                        price_changed = gift_row.sale_price_nano != sale_price_nano
                        for k, v in gift_data.items():
                            setattr(gift_row, k, v)
                    else:
                        session.add(Gift(gift_id=gid, first_seen_at=datetime.now(timezone.utc), **gift_data))

                    # Record price history only on first sight or price change —
                    # otherwise the table explodes at tens of thousands of gifts/cycle.
                    if price_changed:
                        session.add(PriceHistory(
                            gift_id=gid,
                            price_nano=sale_price_nano,
                            price_ton=nano_to_ton(sale_price_nano),
                        ))

                # Mark gifts no longer on sale
                all_existing = await session.execute(
                    select(Gift).where(Gift.is_on_sale == True)
                )
                for row in all_existing.scalars():
                    if row.gift_id not in seen_gift_ids:
                        row.is_on_sale = False
                        row.updated_at = datetime.now(timezone.utc)

                await session.commit()
            logger.info(f"Stored {len(seen_gift_ids)} gifts, marked others as off-sale")
        except Exception as e:
            logger.error(f"Gifts collection failed: {e}", exc_info=True)

    async def scan_new_listings(self, max_pages: int = 25) -> list[str]:
        """Fast scan of the cheapest listings — detect & store newly-listed gifts.

        Unlike the full sweep, this does NOT mark unseen gifts off-sale (it only
        looks at a slice). Returns the list of newly-seen gift ids.
        """
        if not self.auth.has_credentials:
            return []
        new_ids: list[str] = []
        try:
            async with MRKTClient(self.auth) as client:
                gifts = await client.get_all_gifts_on_sale(collection_names=[], max_pages=max_pages)

            fetched_ids = [g.get("id") for g in gifts if g.get("id")]
            if not fetched_ids:
                return []

            async with async_session() as session:
                existing_rows = (
                    await session.execute(select(Gift).where(Gift.gift_id.in_(fetched_ids)))
                ).scalars().all()
                by_id = {r.gift_id: r for r in existing_rows}

                for g in gifts:
                    gid = g.get("id")
                    if not gid:
                        continue
                    sale_price_nano = g.get("salePrice", 0)
                    data = map_gift_data(g)
                    row = by_id.get(gid)
                    if row:
                        price_changed = row.sale_price_nano != sale_price_nano
                        for k, v in data.items():
                            setattr(row, k, v)
                    else:
                        price_changed = True
                        new_ids.append(gid)
                        session.add(Gift(
                            gift_id=gid,
                            first_seen_at=datetime.now(timezone.utc),
                            **data,
                        ))
                    if price_changed:
                        session.add(PriceHistory(
                            gift_id=gid,
                            price_nano=sale_price_nano,
                            price_ton=nano_to_ton(sale_price_nano),
                        ))
                await session.commit()

            if new_ids:
                logger.info(f"Scan: {len(new_ids)} new listings detected")
                await self._enrich_harmony_colors()
        except Exception as e:
            logger.error(f"Scan failed: {e}", exc_info=True)
        return new_ids

    async def _enrich_harmony_colors(self):
        """Download model stickers (once per model) and cache their dominant color.

        Bounded to models present in the current on-sale set that don't yet have a
        color, so repeat runs only fetch newly-seen models.
        """
        try:
            async with async_session() as session:
                res = await session.execute(
                    select(Gift.collection_name, Gift.model_name, Gift.image_url)
                    .where(Gift.is_on_sale == True, Gift.image_url != "")
                )
                model_url: dict[tuple[str, str], str] = {}
                for col, mod, url in res.all():
                    model_url.setdefault((col, mod), url)

                res = await session.execute(select(ModelInfo))
                rows = {(m.collection_name, m.model_name): m for m in res.scalars()}

                # Re-fetch when palette is missing (covers models that only had the
                # older single dominant_color) so monochrome scoring gets full data.
                todo = [
                    (key, url)
                    for key, url in model_url.items()
                    if key in rows and not rows[key].palette
                ]
                if not todo:
                    logger.info("Harmony: all on-sale models already have palettes")
                    return

                sem = asyncio.Semaphore(12)
                headers = {"referer": "https://cdn.tgmrkt.io/"}
                done = 0

                async with httpx.AsyncClient(timeout=20.0, headers=headers) as client:
                    async def fetch_one(key, url):
                        nonlocal done
                        async with sem:
                            try:
                                r = await client.get(url)
                                if r.status_code == 200:
                                    pal = extract_palette(r.content, k=3)
                                    if pal:
                                        rows[key].palette = json.dumps(pal)
                                        rows[key].dominant_color = pal[0][0]
                                        done += 1
                            except Exception as e:  # noqa: BLE001
                                logger.debug(f"color fetch failed {url}: {e}")

                    await asyncio.gather(*(fetch_one(k, u) for k, u in todo))

                await session.commit()
                logger.info(f"Harmony: extracted palette for {done}/{len(todo)} models")
        except Exception as e:
            logger.error(f"Harmony enrichment failed: {e}", exc_info=True)
