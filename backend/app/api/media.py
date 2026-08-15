"""Media proxy — serves NFT symbol images same-origin.

The MRKT CDN doesn't send CORS headers, so browsers refuse to use its images as
CSS `mask-image` (needed to tint the backdrop symbol pattern). Proxying through
our own origin makes the mask work. Cached in memory per symbol URL.
"""

import io
import httpx
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from PIL import Image

from app.database import get_session
from app.models import Gift

router = APIRouter(prefix="/api", tags=["media"])

_png_cache: dict[str, bytes] = {}


async def _fetch_png(url: str) -> bytes | None:
    if url in _png_cache:
        return _png_cache[url]
    try:
        async with httpx.AsyncClient(
            timeout=20.0, headers={"referer": "https://cdn.tgmrkt.io/"}
        ) as c:
            r = await c.get(url)
        if r.status_code != 200:
            return None
        img = Image.open(io.BytesIO(r.content)).convert("RGBA")
    except Exception:
        return None
    buf = io.BytesIO()
    img.save(buf, "PNG")
    data = buf.getvalue()
    _png_cache[url] = data
    return data


@router.get("/symbol/{gift_id}")
async def symbol_png(gift_id: str, session: AsyncSession = Depends(get_session)) -> Response:
    row = (
        await session.execute(select(Gift.symbol_image_url).where(Gift.gift_id == gift_id))
    ).first()
    if not row or not row[0]:
        raise HTTPException(status_code=404, detail="No symbol for this gift")
    data = await _fetch_png(row[0])
    if not data:
        raise HTTPException(status_code=404, detail="Symbol image unavailable")
    return Response(
        content=data,
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=86400"},
    )
