# SATIYSAR — Корпоративный заказ еды

Telegram Mini App для заказа еды, кофе и снеков внутри компании SATIYSAR. Без оплаты, для сотрудников.

## Возможности

- **Меню** — еда, кофе, снеки с категориями
- **Корзина** — добавление позиций, комментарий к заказу
- **Мои заказы** — история заказов и их статусы
- **Админ-панель** — управление заказами (смена статуса) и меню (скрытие/показ позиций)

## Структура проекта

```
tg_bot_mini_app/
├── main.py           # FastAPI-сервер (Mini App + API)
├── bot.py            # Telegram-бот
├── config.py         # Конфигурация
├── api/              # REST API
├── database/         # Модели и БД (SQLite)
├── templates/        # HTML шаблоны
├── static/           # CSS, JS
└── requirements.txt
```

## Быстрый старт

### 1. Установка

```bash
cd tg_bot_mini_app
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Конфигурация

Скопируйте `.env.example` в `.env` и заполните:

```bash
cp .env.example .env
```

В `.env`:

- `BOT_TOKEN` — токен от [@BotFather](https://t.me/BotFather)
- `APP_URL` — URL вашего приложения (для Mini App нужен **HTTPS**)
- `ADMIN_SECRET` — секретный ключ для входа в админку
- `ADMIN_IDS` — (опционально) ID админов в Telegram для ограничения доступа

### 3. Локальная разработка с ngrok

Для работы Mini App в Telegram нужен HTTPS. Проще всего использовать [ngrok](https://ngrok.com):

```bash
# Терминал 1: запуск веб-сервера
uvicorn main:app --host 0.0.0.0 --port 8000

# Терминал 2: туннель
ngrok http 8000
```

Скопируйте HTTPS-URL из ngrok (например, `https://abc123.ngrok.io`) и укажите в `.env`:

```
APP_URL=https://abc123.ngrok.io
```

При каждом перезапуске ngrok URL меняется — обновляйте `APP_URL`.

### 4. Запуск

```bash
# Терминал 1: веб-сервер
uvicorn main:app --host 0.0.0.0 --port 8000

# Терминал 2: бот
python bot.py
```

### 5. Использование

1. Откройте бота в Telegram
2. Нажмите `/start`
3. Нажмите кнопку «🍽️ Открыть меню»
4. Выберите категорию, добавьте позиции в корзину, оформите заказ

### 6. Админ-панель

Откройте в браузере: `https://ваш-url/admin` (или `http://localhost:8000/admin` локально).

Введите секретный ключ из `ADMIN_SECRET` для входа.

В админке можно:
- Менять статусы заказов (Ожидает → Принят → Готовится → Готов → Выполнен)
- Скрывать и показывать позиции в меню

## API

### Публичные эндпоинты (Mini App)

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/api/menu` | Список категорий и позиций |
| POST | `/api/orders` | Создать заказ |
| GET | `/api/orders/{telegram_id}` | Заказы пользователя |

### Админ-эндпоинты

Требуют заголовок `X-Admin-Secret` с секретным ключом.

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/admin/api/orders` | Список заказов |
| PATCH | `/admin/api/orders/{id}/status` | Изменить статус |
| GET | `/admin/api/menu` | Полное меню |
| PATCH | `/admin/api/menu/items/{id}` | Изменить позицию |

## Демо без Telegram

Mini App можно открыть в браузере для проверки UI:

```
http://localhost:8000/?tg_id=123456&username=ivan&first_name=Иван
```

Параметры `tg_id`, `username`, `first_name` используются как данные пользователя, если приложение открыто не из Telegram.

## Продакшен

Для продакшена:

1. Разверните приложение на сервере с HTTPS (nginx + Let's Encrypt)
2. Укажите постоянный `APP_URL` в `.env`
3. Настройте systemd/supervisor для автозапуска `uvicorn` и `bot.py`

## Лицензия

MIT
