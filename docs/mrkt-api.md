# MRKT API — карта эндпоинтов

База: `https://api.tgmrkt.io/api/v1`
Авторизация: заголовок `Authorization: <token>` **И** cookie `access_token=<token>` (нужны оба).
Токен: `POST /auth` с телом `{"data": "<initData>"}` → `{"token": "..."}`. initData живёт ~сутки.
WebSocket: `wss://ws.mrkt.io` (Socket.IO) — см. раздел «Реалтайм».

Составлено из JS-бандла приложения + живого тестирования (2026-08-06). ✅ = проверено, отвечает.

## Аутентификация / профиль
| Метод | Путь | Назначение |
|---|---|---|
| POST | `/auth` ✅ | обмен initData на токен |
| GET | `/me` ✅ | текущий пользователь (id, accountId, регистрация) |
| GET | `/profile` | профиль |
| GET | `/balance` | баланс |
| GET | `/wallet`, `/wallet/withdraw/tons` | кошелёк / вывод |
| GET | `/configs` ✅ | конфиг маркета (OfferDuration, MinDeposit, лимиты…) |
| GET | `/locales`, `/language`, `/get_locale` | локализация |

## Подарки (gifts) — ядро для нас
| Метод | Путь | Тело / примечание |
|---|---|---|
| POST | `/gifts/saling` ✅ | листинги на продаже. `ordering ∈ {None, Price, Number, BackgroundRarity}` (даты листинга НЕТ), `lowToHigh`, `minPrice/maxPrice` (nano), `count` (макс **20**), `cursor` |
| POST | `/gifts/saling/by-ids` | листинги по списку id |
| POST | `/gifts/by-ids` | подарки по id |
| GET | `/gifts/gift/{id}` ✅ | один подарок |
| GET | `/gifts/collections` ✅ | коллекции: `name, floorPriceNanoTons, previousDayFloorPriceNanoTons, volume` |
| POST | `/gifts/models` ✅ | тело `{"Collections":[...]}` → модели: `rarityPerMille, floorPriceNanoTons` |
| POST | `/gifts/backdrops` ✅ | тело `{"Collections":[...]}` → фоны: `backdropName, colorsCenterColor, colorsEdgeColor, rarityPerMille, floorNanoTons` |
| POST | `/gifts/symbols` ✅ | тело `{"Collections":[...]}` → символы: `symbolName, rarityPerMille` |
| GET | `/gift-statistics` ✅ | сводная статистика (amount, volume…) |
| POST | `/gifts/buy`, `/gifts/buy-by-price-range` | ⚠️ покупка (НЕ используем) |
| POST | `/gifts/sale`, `/sale/cancel`, `/sale/change-price` | ⚠️ выставление/цена |

## Заявки на покупку (orders / биды) — полезно для «недооценки»
| Метод | Путь | Примечание |
|---|---|---|
| GET | `/orders/all-collection-top` ✅ | топ-биды по всем коллекциям: `collectionName, priceMinNanoTONs, priceMaxNanoTONs` |
| GET | `/orders/top?collectionName=…` | топ-бид по коллекции (нужен `collectionName`) |
| GET/POST | `/orders`, `/orders/create`, `/orders/cancel/{}`, `/orders/get-my-orders` | мои заявки |
| GET | `/orders/gifts-history/{}` | история сделок по подарку |

## Активность / лента
| Метод | Путь | Примечание |
|---|---|---|
| GET | `/activities/with-totals` ✅ | активность **моего** аккаунта (не глобальная лента) |
| GET | `/activities/notifications-count` ✅ | счётчик уведомлений |
| GET | `/history` ✅ | история **моих** сделок |
| POST | `/feed`, `/feed/gift/{}` | лента (нужно спец. тело) |

## Прочее (не относится к анализатору)
Каналы `/channels/*`, бандлы `/gifts-bundles/*`, стикеры `/sticker-sets/*`, розыгрыши `/giveaways/*`,
лутбоксы `/lootboxes/*`, игры `/bang/*` `/plinko/*` `/pvp/*`, NFT-игры `/notgames/*`, Pulse `/pulse/*`,
Stars `/stars-*`, TG Premium `/tg-premium-orders/*`, транзакции `/transactions/*`.

## Реалтайм
- **WebSocket `wss://ws.mrkt.io`** (Socket.IO). В бандле видны события игр (`bang_game_*`) и
  системные (`connect/disconnect/join_room`). Рыночные события (новый листинг/продажа) вероятно
  идут через комнаты (`join_room`) — требует живого перехвата сокета, чтобы узнать имена событий.
- У `/gifts/saling` **нет** сортировки по дате листинга → «недавно выставленные» напрямую не выгрузить.
  Практичный способ ловить новые: частый поллинг + дифф gift_id против БД (новый id = новый листинг).

## Что из этого стоит подключить в анализатор
1. `/gifts/backdrops` + `/gifts/symbols` → заполнить **редкость фона и символа** (сейчас часто null) → точнее score.
2. `/orders/all-collection-top` → «спред между флором и топ-бидом» = сигнал ликвидности/недооценки.
3. `/gifts/collections` → объём коллекции (для фильтра «по объёму», пункт из ТЗ).
