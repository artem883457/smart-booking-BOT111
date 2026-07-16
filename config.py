"""
config.py — Smart Booking Bot Configuration
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ── Bot ──────────────────────────────────────────────────────────────────────
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

# ── Database ─────────────────────────────────────────────────────────────────
DB_PATH: str = os.getenv("DB_PATH", "database/smart_booking.db")

# ── Reminder ─────────────────────────────────────────────────────────────────
REMINDER_HOURS: int = int(os.getenv("REMINDER_HOURS", "2"))
OWNER_ID: int = int(os.getenv("OWNER_ID", "0"))

# ── Default services list ─────────────────────────────────────────────────────
DEFAULT_SERVICES = [
    ("✂️ Парикмахерская", 60),
    ("💅 Маникюр", 60),
    ("🧔 Барбер", 45),
    ("💄 Макияж", 60),
    ("🧖 Косметология", 90),
]

# ── Available time slots ──────────────────────────────────────────────────────
TIME_SLOTS = [
    "09:00", "10:00", "11:00", "12:00", "13:00",
    "14:00", "15:00", "16:00", "17:00", "18:00",
]

# ── Roles ─────────────────────────────────────────────────────────────────────
ROLE_OWNER = "owner"
ROLE_ADMIN = "admin"
ROLE_CLIENT = "client"
