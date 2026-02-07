"""
Telegram Bot for SATIYSAR Food Order Mini App.
Запуск: python bot.py
"""
import logging
import sys

from telegram import Update, WebAppInfo, KeyboardButton, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes

import config

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
    stream=sys.stdout,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


def build_main_keyboard():
    """Клавиатура с кнопкой открытия Mini App."""
    url = config.APP_URL.rstrip("/") + "/"
    if not url.startswith("http"):
        logger.warning("APP_URL должен начинаться с https:// для Mini App в Telegram")
    return ReplyKeyboardMarkup(
        [[
            KeyboardButton(
                text="🍽️ Открыть меню",
                web_app=WebAppInfo(url=url),
            )
        ]],
        resize_keyboard=True,
        input_field_placeholder="Нажмите кнопку ниже для заказа",
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик /start."""
    if not update.message:
        return
    user = update.effective_user
    await update.message.reply_text(
        f"Привет, {user.first_name or 'коллега'}! 👋\n\n"
        "Добро пожаловать в корпоративное питание SATIYSAR.\n"
        "Выберите блюда, кофе или снеки — всё бесплатно для сотрудников.",
        reply_markup=build_main_keyboard(),
    )


async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Открыть Mini App по команде /menu."""
    if not update.message:
        return
    await update.message.reply_text(
        "Откройте приложение по кнопке ниже 👇",
        reply_markup=build_main_keyboard(),
    )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик ошибок — логирует и не даёт боту упасть."""
    logger.error("Исключение при обработке: %s", context.error, exc_info=context.error)


def main() -> None:
    """Запуск бота."""
    if not config.BOT_TOKEN:
        logger.error("BOT_TOKEN не задан! Создайте файл .env на основе .env.example")
        sys.exit(1)

    app = Application.builder().token(config.BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", menu))
    app.add_error_handler(error_handler)

    logger.info("Бот запущен. Mini App URL: %s", config.APP_URL)
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
