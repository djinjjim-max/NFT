# MRKT NFT Gift Analyzer

*Читать на других языках: [English](README.en.md)*

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15-000000?logo=nextdotjs&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![License](https://img.shields.io/badge/License-MIT-yellow)

**«Bloomberg Terminal» для Telegram Gifts** — аналитический радар недооценённых NFT-подарков на маркетплейсе MRKT (`tgmrkt.io`). Без автопокупки и автопродажи: инструмент только считает сигналы, финальное решение остаётся за человеком.

## Стек

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy (async), SQLite (aiosqlite), APScheduler, httpx, Pillow, NumPy
- **Frontend**: Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS, Recharts, Lucide

## Как работает

1. **Collector** каждые N минут опрашивает `api.tgmrkt.io` (gifts, models, backdrops), сохраняет данные в SQLite и пишет снапшоты цены.
2. **Analyzer** пересчитывает score 0–100 для каждого подарка по взвешенным факторам:
   - **Price** (40) — размер скидки от floor-цены;
   - **Model rarity** (25) — по `modelRarityPerMille`;
   - **Backdrop rarity** (15);
   - **Symbol rarity** (10);
   - **Number** (10) — красивые и малые номера.
3. **Рекомендация**: `BUY` при score ≥ 85, `WATCH` при ≥ 70, иначе `SKIP`.
4. **Real-time scanner** отдельным быстрым циклом опрашивает самые дешёвые лоты и ловит только что выставленные подарки.
5. **Frontend** показывает таблицу с фильтрами, статистику и детальную карточку с историей цены.

## Структура проекта

```
NFT/
├─ backend/                 # FastAPI-приложение
│  ├─ app/
│  │  ├─ main.py            # точка входа, роуты, CORS, lifespan
│  │  ├─ config.py          # настройки из .env (pydantic-settings)
│  │  ├─ database.py        # async-подключение к SQLite
│  │  ├─ models.py          # ORM-модели (gifts, снапшоты цен)
│  │  ├─ collector.py       # сбор данных с MRKT API
│  │  ├─ analyzer.py        # расчёт score и рекомендаций
│  │  ├─ harmony.py         # эвристика цветовой гармонии модель × фон
│  │  ├─ mrkt_client.py     # HTTP-клиент MRKT + авторизация
│  │  ├─ scheduler.py       # APScheduler: периодические задачи
│  │  └─ api/               # роутеры: gifts, analytics, media
│  ├─ requirements.txt
│  └─ .env.example
├─ frontend/                # Next.js-дашборд
│  └─ src/
│     ├─ app/               # App Router (главная + карточка /gift/[id])
│     ├─ components/        # Filters, GiftCard, PriceChart, StatsCards и т.д.
│     └─ lib/               # api-клиент и типы
├─ docs/mrkt-api.md         # заметки по MRKT API
├─ start.bat / start.ps1    # запуск backend+frontend одной командой (Windows)
└─ README.md
```

## Запуск

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate         # Windows (для Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env         # затем заполнить (см. «Авторизация»)
uvicorn app.main:app --reload --port 8000
```

Swagger-документация: <http://127.0.0.1:8000/docs>

#### Авторизация

Поддерживаются два режима (задаются в `.env`):

1. **Предпочтительный — `MRKT_INIT_DATA`** (динамический). Backend сам вызывает `POST /api/v1/auth`, кеширует токен в памяти и автоматически обновляет его при `401/403`. Где взять: DevTools в MRKT WebApp → `window.Telegram.WebApp.initData` (строка вида `query_id=...&user=...&auth_date=...&hash=...`).
2. **Legacy — `MRKT_TOKEN`** (статический). Готовый Bearer из DevTools; работает до истечения, потом обновлять вручную.

Без учётных данных коллектор не собирает новые данные, но API продолжает отдавать то, что уже в базе. Ручное обновление токена: `POST /api/auth/refresh`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Дашборд: <http://localhost:3000>. Фронтенд проксирует `/api/*` на backend (см. `next.config.mjs`).

## Полезные команды

Ручной запуск сбора:

```bash
curl -X POST http://127.0.0.1:8000/api/collect/run
```

Изменить интервал сбора (в минутах):

```bash
curl -X POST http://127.0.0.1:8000/api/scheduler/interval \
  -H "Content-Type: application/json" \
  -d '{"minutes": 3}'
```

## Дальнейшие планы

- Полноценный Vision AI (Gemini) для оценки гармонии «цвет × модель × фон» вместо текущей эвристики.
- Telegram-уведомления при сигналах `BUY`.
- Дифф-анализ: новые лоты и резкие падения цены.
- Миграция на PostgreSQL.

## Лицензия

[MIT](LICENSE)

> Проект создан в образовательных целях. Он не связан с MRKT/`tgmrkt.io` и не является финансовой рекомендацией.
