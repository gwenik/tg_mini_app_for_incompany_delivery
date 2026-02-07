"""Configuration for SATIYSAR Food Order Bot."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

# Telegram
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
APP_URL = os.getenv("APP_URL", "http://localhost:8000").rstrip("/")

# Admin
ADMIN_SECRET = os.getenv("ADMIN_SECRET", "change_me_in_production")
ADMIN_IDS = [
    int(x.strip())
    for x in os.getenv("ADMIN_IDS", "").split(",")
    if x.strip().isdigit()
]

# Database
DATABASE_URL = f"sqlite+aiosqlite:///{BASE_DIR / 'satiysar.db'}"
