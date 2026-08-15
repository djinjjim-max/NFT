"""Color-harmony engine — does an NFT's backdrop match its model's colors?

Fast, local, deterministic (no ML):
  1. Extract the model's dominant *saturated* color from its sticker thumbnail.
  2. Compare it to the backdrop color (from the API) using hue relationships
     (complementary / analogous / triadic / monochrome) plus lightness contrast.

The community values gifts where the backdrop harmonises with the model, so this
produces a 0..10 score used as a separate filter/sort dimension (not in the total).
"""

import colorsys
import io
import logging

import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)


def hex_to_rgb(h: str | None) -> tuple[int, int, int] | None:
    h = (h or "").lstrip("#")
    if len(h) != 6:
        return None
    try:
        return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    except ValueError:
        return None


def rgb_to_hex(rgb) -> str:
    return "#" + "".join(format(int(max(0, min(255, c))), "02x") for c in rgb)


def extract_dominant_color(image_bytes: bytes) -> str | None:
    """Dominant, saturated color of a model sticker (ignores transparent + gray/outline pixels)."""
    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
    except Exception as e:  # noqa: BLE001
        logger.debug(f"image open failed: {e}")
        return None

    img.thumbnail((72, 72))
    arr = np.asarray(img, dtype=np.float32)
    if arr.ndim != 3 or arr.shape[2] != 4:
        return None

    rgb = arr[:, :, :3] / 255.0
    alpha = arr[:, :, 3]
    mask = alpha > 128  # opaque = the model itself
    if int(mask.sum()) < 10:
        return None

    pal = extract_palette(image_bytes, k=1)
    return pal[0][0] if pal else None


def extract_palette(image_bytes: bytes, k: int = 3) -> list[tuple[str, float]]:
    """Top-k dominant *saturated* colors of a model sticker with pixel-share weights.

    Returns [(#rrggbb, weight), ...] with weights summing to ~1 over kept pixels.
    A richer descriptor than a single color — lets harmony measure how much of the
    model shares the backdrop's hue (tonal coverage = monochrome-ness).
    """
    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
    except Exception as e:  # noqa: BLE001
        logger.debug(f"image open failed: {e}")
        return []

    img.thumbnail((72, 72))
    arr = np.asarray(img, dtype=np.float32)
    if arr.ndim != 3 or arr.shape[2] != 4:
        return []

    rgb = arr[:, :, :3] / 255.0
    alpha = arr[:, :, 3]
    mask = alpha > 128
    if int(mask.sum()) < 10:
        return []

    px = rgb[mask]
    mx = px.max(axis=1)
    mn = px.min(axis=1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    keep = (sat > 0.18) & (mx > 0.15) & (mx < 0.97)
    chosen = px[keep] if int(keep.sum()) >= 10 else px
    total = len(chosen)
    if total == 0:
        return []

    q = np.clip(np.floor(chosen * 8).astype(int), 0, 7)
    keys = q[:, 0] * 64 + q[:, 1] * 8 + q[:, 2]
    vals, counts = np.unique(keys, return_counts=True)
    order = np.argsort(counts)[::-1][:k]
    palette: list[tuple[str, float]] = []
    for idx in order:
        sel = chosen[keys == vals[idx]]
        hexc = rgb_to_hex((sel.mean(axis=0) * 255).round())
        palette.append((hexc, round(float(counts[idx]) / total, 4)))
    return palette


def _luminance(rgb) -> float:
    r, g, b = (c / 255.0 for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _hue_deg(rgb) -> float:
    r, g, b = (c / 255.0 for c in rgb)
    h, _, _ = colorsys.rgb_to_hls(r, g, b)
    return h * 360.0


def _sat_hls(rgb) -> float:
    r, g, b = (c / 255.0 for c in rgb)
    _, _, s = colorsys.rgb_to_hls(r, g, b)
    return s


def harmony_score(
    model_hex: str | None,
    bd_center_hex: str | None,
    bd_edge_hex: str | None = None,
) -> tuple[float, str]:
    """Return (score 0..10, human label) for backdrop<->model color match.

    The MRKT community prizes *tonal cohesion* — the model sits in the SAME color
    family as its backdrop (monochrome / analogous), so the gift reads as one piece
    (e.g. teal statue on green, purple pen on purple). So we reward hue PROXIMITY
    (not complementary contrast) plus similar saturation, with a mild lightness
    allowance so the model is still readable against the backdrop.
    """
    m = hex_to_rgb(model_hex)
    b = hex_to_rgb(bd_center_hex) or hex_to_rgb(bd_edge_hex)
    if not m or not b:
        return (5.0, "n/a")

    dh = abs(_hue_deg(m) - _hue_deg(b))
    if dh > 180:
        dh = 360 - dh

    # Hue proximity — strongly favour monochrome: full credit only for near-equal
    # hue, zero once the hue diverges past ~75 deg. This pushes the truly tonal
    # (model color ~= backdrop color) gifts to the top, as the community prefers.
    hue_prox = max(0.0, 1.0 - dh / 75.0)

    # Saturation similarity — same "vividness" reads as one palette.
    sat_sim = 1.0 - abs(_sat_hls(m) - _sat_hls(b))

    # Lightness: some difference keeps the model readable, but big contrast breaks
    # the tonal blend. Sweet spot ~0.04..0.35; too flat or too harsh loses points.
    dl = abs(_luminance(m) - _luminance(b))
    if 0.04 <= dl <= 0.35:
        light = 1.0
    elif dl < 0.04:
        light = 0.7  # nearly invisible
    else:
        light = max(0.3, 1.0 - (dl - 0.35) * 1.6)  # too contrasty

    # Hue dominates so monochrome wins decisively.
    score = 10.0 * (0.72 * hue_prox + 0.18 * sat_sim + 0.10 * light)

    # Label by hue relationship (from the cohesion point of view).
    if dh <= 20:
        label = "тон-в-тон"
    elif dh <= 50:
        label = "аналоговые"
    elif dh <= 90:
        label = "смежные"
    else:
        label = "контраст"

    return (round(max(0.0, min(10.0, score)), 1), label)


def _circ_hue_dist(h1: float, h2: float) -> float:
    d = abs(h1 - h2)
    return min(d, 360 - d)


NEAR_HUE_DEG = 30.0  # a palette color within this hue of the backdrop = "same family"


def harmony_from_palette(
    palette: list[tuple[str, float]],
    bd_center_hex: str | None,
    bd_edge_hex: str | None = None,
) -> tuple[float, str]:
    """Monochrome-aware harmony from a model PALETTE (not a single color).

    Measures *tonal coverage*: how much of the model's color mass shares the
    backdrop's hue family. A gift where nearly all of the model matches the
    backdrop hue = truly monochrome = top score. Multi-color models are judged
    by the fraction that blends in, not by one (possibly off) dominant color.
    """
    if not palette:
        return (5.0, "n/a")
    bd_hues = [_hue_deg(c) for c in (hex_to_rgb(bd_center_hex), hex_to_rgb(bd_edge_hex)) if c]
    if not bd_hues:
        return (5.0, "n/a")

    total_w = sum(w for _, w in palette) or 1.0
    coverage = 0.0          # weight whose hue is within NEAR_HUE_DEG of backdrop
    weighted_hue_dist = 0.0
    for hexc, w in palette:
        rgb = hex_to_rgb(hexc)
        if not rgb:
            continue
        d = min(_circ_hue_dist(_hue_deg(rgb), bh) for bh in bd_hues)
        weighted_hue_dist += w * d
        if d <= NEAR_HUE_DEG:
            coverage += w
    coverage /= total_w
    mean_hue_dist = weighted_hue_dist / total_w

    # hue term: high coverage AND low average hue distance = monochrome
    hue_term = 0.6 * coverage + 0.4 * max(0.0, 1.0 - mean_hue_dist / 60.0)

    # saturation / lightness vs backdrop, from the dominant (top-weight) color
    top_rgb = hex_to_rgb(palette[0][0])
    b_rgb = hex_to_rgb(bd_center_hex) or hex_to_rgb(bd_edge_hex)
    sat_sim = 1.0 - abs(_sat_hls(top_rgb) - _sat_hls(b_rgb))
    dl = abs(_luminance(top_rgb) - _luminance(b_rgb))
    if 0.04 <= dl <= 0.35:
        light = 1.0
    elif dl < 0.04:
        light = 0.7
    else:
        light = max(0.3, 1.0 - (dl - 0.35) * 1.6)

    score = 10.0 * (0.78 * hue_term + 0.14 * sat_sim + 0.08 * light)

    if coverage >= 0.8 and mean_hue_dist <= 20:
        label = "монохром"
    elif coverage >= 0.6:
        label = "тон-в-тон"
    elif mean_hue_dist <= 50:
        label = "аналоговые"
    else:
        label = "контраст"

    return (round(max(0.0, min(10.0, score)), 1), label)
