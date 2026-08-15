"""HTTP client and auth service for MRKT marketplace API (api.tgmrkt.io)."""

import asyncio
import httpx
import logging
from typing import Any

logger = logging.getLogger(__name__)

BASE_URL = "https://api.tgmrkt.io/api/v1"

DEFAULT_HEADERS = {
    "Referer": "https://cdn.tgmrkt.io/",
    "Origin": "https://cdn.tgmrkt.io",
    "Content-Type": "application/json",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ru,en;q=0.9",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36"
    ),
}


class MRKTAuth:
    """
    Manages MRKT authentication.

    Preferred flow: hold Telegram WebApp `init_data`, exchange it at
    `POST /api/v1/auth` for a fresh token, cache in memory, and refresh
    automatically on 401/403.

    Fallback: if a static token is provided, use it directly (legacy mode).
    """

    def __init__(self, init_data: str = "", static_token: str = ""):
        self.init_data = init_data.strip()
        self.static_token = static_token.strip()
        self._token: str | None = self.static_token or None
        self._lock = asyncio.Lock()

    @property
    def has_credentials(self) -> bool:
        return bool(self.init_data or self.static_token)

    async def token(self) -> str | None:
        """Return current token, obtaining one if we have init_data and none cached."""
        if self._token:
            return self._token
        if self.init_data:
            return await self.refresh()
        return None

    async def refresh(self) -> str | None:
        """Force-refresh the token via POST /auth. Serialised to avoid stampede."""
        async with self._lock:
            if not self.init_data:
                self._token = self.static_token or None
                return self._token

            # MRKT auth endpoint payload shape — confirmed working: {"data": <initData>}.
            # Alternate keys kept as fallbacks in case the API changes.
            payloads = [
                {"data": self.init_data},
                {"initData": self.init_data},
                {"init_data": self.init_data},
            ]

            async with httpx.AsyncClient(timeout=30.0, headers=DEFAULT_HEADERS) as c:
                for p in payloads:
                    try:
                        r = await c.post(f"{BASE_URL}/auth", json=p)
                    except Exception as e:
                        logger.debug(f"auth POST error with keys {list(p)}: {e}")
                        continue
                    if r.status_code == 200:
                        try:
                            data = r.json()
                        except Exception:
                            continue
                        token = (
                            data.get("token")
                            or data.get("authToken")
                            or data.get("accessToken")
                            or data.get("access_token")
                        )
                        if token:
                            self._token = token
                            logger.info("MRKTAuth: fresh token obtained")
                            return token
                    else:
                        logger.debug(
                            f"auth returned {r.status_code} for keys {list(p)}: "
                            f"{r.text[:200]}"
                        )

            # If auth failed but we have a static fallback, keep using it.
            if self.static_token:
                self._token = self.static_token
                logger.warning("MRKTAuth: /auth failed, falling back to static MRKT_TOKEN")
                return self.static_token

            logger.warning("MRKTAuth: could not obtain a token")
            return None


class MRKTClient:
    """Async HTTP client with automatic auth refresh on 401/403."""

    def __init__(self, auth: MRKTAuth):
        self.auth = auth
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self):
        self._client = httpx.AsyncClient(timeout=httpx.Timeout(30.0))
        return self

    async def __aexit__(self, *args):
        if self._client:
            await self._client.aclose()

    @property
    def client(self) -> httpx.AsyncClient:
        if not self._client:
            raise RuntimeError("MRKTClient not initialized. Use 'async with' context.")
        return self._client

    async def _request(self, method: str, path: str, **kwargs) -> httpx.Response:
        """Send a request, refreshing the token once on 401/403.

        MRKT requires the token both as an `Authorization` header AND as an
        `access_token` cookie — sending only one is rejected.
        """
        for attempt in (0, 1):
            token = await self.auth.token()
            headers = dict(DEFAULT_HEADERS)
            cookies = {}
            if token:
                headers["Authorization"] = token
                cookies["access_token"] = token
            headers.update(kwargs.pop("headers", {}) or {})
            extra_cookies = kwargs.pop("cookies", None) or {}
            cookies.update(extra_cookies)

            r = await self.client.request(
                method,
                f"{BASE_URL}{path}",
                headers=headers,
                cookies=cookies,
                **kwargs,
            )

            if r.status_code in (401, 403) and attempt == 0 and self.auth.init_data:
                logger.info(f"{r.status_code} on {path} — refreshing token and retrying")
                await self.auth.refresh()
                continue
            return r

        return r  # unreachable but keeps type-checker happy

    # ── Gifts on sale ────────────────────────────
    async def get_gifts_on_sale(
        self,
        collection_names: list[str] | None = None,
        model_names: list[str] | None = None,
        backdrop_names: list[str] | None = None,
        symbol_names: list[str] | None = None,
        ordering: str = "Price",
        low_to_high: bool = True,
        min_price: int | None = None,
        max_price: int | None = None,
        count: int = 20,
        cursor: str = "",
    ) -> dict[str, Any]:
        payload = {
            "collectionNames": collection_names or [],
            "modelNames": model_names or [],
            "backdropNames": backdrop_names or [],
            "symbolNames": symbol_names or [],
            "ordering": ordering,
            "lowToHigh": low_to_high,
            "maxPrice": max_price,
            "minPrice": min_price,
            "mintable": None,
            "number": None,
            "count": count,
            "cursor": cursor,
            "query": None,
            "promotedFirst": False,
        }
        r = await self._request("POST", "/gifts/saling", json=payload)
        r.raise_for_status()
        return r.json()

    async def get_all_gifts_on_sale(
        self,
        collection_names: list[str] | None = None,
        max_pages: int = 3000,
    ) -> list[dict]:
        """Paginate the whole global saling feed (20 gifts/page) until exhausted."""
        all_gifts: list[dict] = []
        cursor = ""
        for page in range(max_pages):
            data = await self.get_gifts_on_sale(
                collection_names=collection_names,
                count=20,
                cursor=cursor,
            )
            gifts = data.get("gifts", [])
            all_gifts.extend(gifts)
            cursor = data.get("cursor")
            if (page + 1) % 50 == 0:
                logger.info(f"Page {page + 1}: total {len(all_gifts)} gifts")
            if not cursor or len(gifts) < 20:
                break
        logger.info(f"Pagination finished: {len(all_gifts)} gifts over {page + 1} pages")
        return all_gifts

    # ── Models data ──────────────────────────────
    async def get_models(self, collection_names: list[str]) -> list[dict]:
        """Fetch model info (rarity + floor price) for the given collections.

        MRKT requires a non-empty `Collections` list. Caller should batch to avoid
        request size limits.
        """
        if not collection_names:
            return []
        payload = {"Collections": collection_names}
        r = await self._request("POST", "/gifts/models", json=payload)
        r.raise_for_status()
        data = r.json()
        if isinstance(data, list):
            return data
        return data.get("models", data.get("items", []))

    # ── Backdrops data ───────────────────────────
    async def get_backdrops(self) -> list[dict]:
        r = await self._request("GET", "/backdrops")
        r.raise_for_status()
        data = r.json()
        if isinstance(data, list):
            return data
        return data.get("backdrops", data.get("items", []))

    # ── Collections ──────────────────────────────
    async def get_collections(self) -> list[dict]:
        r = await self._request("GET", "/gifts/collections")
        r.raise_for_status()
        data = r.json()
        if isinstance(data, list):
            return data
        return data.get("collections", data.get("items", []))

    # ── Single gift ──────────────────────────────
    async def get_gift(self, gift_id: str) -> dict:
        r = await self._request("GET", f"/gifts/{gift_id}")
        r.raise_for_status()
        return r.json()
