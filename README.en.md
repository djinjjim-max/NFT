# MRKT NFT Gift Analyzer

*Read in other languages: [Русский](README.md)*

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15-000000?logo=nextdotjs&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![License](https://img.shields.io/badge/License-MIT-yellow)

A **"Bloomberg Terminal" for Telegram Gifts** — an analytical radar for undervalued NFT gifts on the MRKT marketplace (`tgmrkt.io`). No auto-buy or auto-sell: the tool only computes signals; the final decision stays with the human.

## Tech stack

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy (async), SQLite (aiosqlite), APScheduler, httpx, Pillow, NumPy
- **Frontend**: Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS, Recharts, Lucide

## How it works

1. **Collector** polls `api.tgmrkt.io` (gifts, models, backdrops) every N minutes, stores data in SQLite and records price snapshots.
2. **Analyzer** recomputes a 0–100 score for every gift from weighted factors:
   - **Price** (40) — discount from the floor price;
   - **Model rarity** (25) — from `modelRarityPerMille`;
   - **Backdrop rarity** (15);
   - **Symbol rarity** (10);
   - **Number** (10) — nice / low numbers.
3. **Recommendation**: `BUY` when score ≥ 85, `WATCH` when ≥ 70, otherwise `SKIP`.
4. **Real-time scanner** runs a separate fast loop over the cheapest listings to catch freshly listed gifts.
5. **Frontend** shows a filterable table, statistics, and a detail card with price history.

## Project structure

```
NFT/
├─ backend/                 # FastAPI application
│  ├─ app/
│  │  ├─ main.py            # entry point, routes, CORS, lifespan
│  │  ├─ config.py          # settings from .env (pydantic-settings)
│  │  ├─ database.py        # async SQLite connection
│  │  ├─ models.py          # ORM models (gifts, price snapshots)
│  │  ├─ collector.py       # data collection from the MRKT API
│  │  ├─ analyzer.py        # score & recommendation logic
│  │  ├─ harmony.py         # model × backdrop colour-harmony heuristic
│  │  ├─ mrkt_client.py     # MRKT HTTP client + auth
│  │  ├─ scheduler.py       # APScheduler periodic jobs
│  │  └─ api/               # routers: gifts, analytics, media
│  ├─ requirements.txt
│  └─ .env.example
├─ frontend/                # Next.js dashboard
│  └─ src/
│     ├─ app/               # App Router (home + /gift/[id] detail)
│     ├─ components/        # Filters, GiftCard, PriceChart, StatsCards, ...
│     └─ lib/               # api client and types
├─ docs/mrkt-api.md         # MRKT API notes
├─ start.bat / start.ps1    # start backend + frontend at once (Windows)
└─ README.md
```

## Getting started

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate         # Windows (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env         # then fill it in (see "Authentication")
uvicorn app.main:app --reload --port 8000
```

Swagger docs: <http://127.0.0.1:8000/docs>

#### Authentication

Two modes are supported (configured in `.env`):

1. **Preferred — `MRKT_INIT_DATA`** (dynamic). The backend calls `POST /api/v1/auth` itself, caches the token in memory and refreshes it automatically on `401/403`. Get it from DevTools while the MRKT WebApp is open → `window.Telegram.WebApp.initData`.
2. **Legacy — `MRKT_TOKEN`** (static). A ready Bearer token from DevTools; works until it expires, then must be refreshed manually.

Without credentials the collector won't fetch new data, but the API keeps serving whatever is already in the database. Manual token refresh: `POST /api/auth/refresh`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Dashboard: <http://localhost:3000>. The frontend proxies `/api/*` to the backend (see `next.config.mjs`).

## Handy commands

Trigger a collection run:

```bash
curl -X POST http://127.0.0.1:8000/api/collect/run
```

Change the collection interval (minutes):

```bash
curl -X POST http://127.0.0.1:8000/api/scheduler/interval \
  -H "Content-Type: application/json" \
  -d '{"minutes": 3}'
```

## Roadmap

- Full Vision AI (Gemini) for the "colour × model × backdrop" harmony scoring instead of the current heuristic.
- Telegram notifications on `BUY` signals.
- Diff analysis: new listings and sharp price drops.
- Migration to PostgreSQL.

## License

[MIT](LICENSE)

> This project is for educational purposes. It is not affiliated with MRKT / `tgmrkt.io` and is not financial advice.
