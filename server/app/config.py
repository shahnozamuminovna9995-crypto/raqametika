"""Platforma sozlamalari (muhit o‘zgaruvchilari orqali o‘zgartiriladi)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("RAQAMETIKA_DATA", BASE_DIR / "data"))
DB_PATH = Path(os.environ.get("RAQAMETIKA_DB", DATA_DIR / "raqametika.db"))
HOST = os.environ.get("RAQAMETIKA_HOST", "127.0.0.1")
PORT = int(os.environ.get("RAQAMETIKA_PORT", "8000"))
SESSION_HOURS = int(os.environ.get("RAQAMETIKA_SESSION_HOURS", "8"))
# Birinchi ishga tushirishda bo‘sh bazaga sintetik (demo) ma’lumot yuklansinmi
AUTO_DEMO = os.environ.get("RAQAMETIKA_AUTO_DEMO", "1") == "1"
# Haqiqiy (server) o‘rnatishda boshlang‘ich administrator paroli (bo‘sh bo‘lsa – Admin2026, faqat lokal sinov uchun)
ADMIN_PASSWORD = os.environ.get("RAQAMETIKA_ADMIN_PASSWORD", "")
# Hisobotlardagi vaqt mintaqasi (soat, UTC ga nisbatan). O‘zbekiston: +5
TZ_HOURS = float(os.environ.get("RAQAMETIKA_TZ_HOURS", "5"))
