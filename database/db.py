"""
database/db.py — Smart Booking Bot Database Layer (aiosqlite)
"""

import aiosqlite
import logging
from datetime import datetime, date
from typing import Optional, List, Dict, Any

from config import DB_PATH, DEFAULT_SERVICES, ROLE_OWNER, ROLE_CLIENT

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════════════════
# INIT
# ═══════════════════════════════════════════════════════════════════════════════

async def init_db() -> None:
    """Create all tables and seed default services if needed."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL")

        # Users table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id          INTEGER PRIMARY KEY,
                tg_id       INTEGER UNIQUE NOT NULL,
                username    TEXT,
                full_name   TEXT,
                role        TEXT NOT NULL DEFAULT 'client',
                created_at  TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)

        # Business owners table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS owners (
                id              INTEGER PRIMARY KEY,
                tg_id           INTEGER UNIQUE NOT NULL,
                business_name   TEXT NOT NULL,
                schedule_info   TEXT DEFAULT '',
                notifications   INTEGER NOT NULL DEFAULT 1,
                created_at      TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)

        # Services table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS services (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL,
                duration    INTEGER NOT NULL DEFAULT 60,
                is_active   INTEGER NOT NULL DEFAULT 1
            )
        """)

        # Clients table (extended client info)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS clients (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                tg_id       INTEGER UNIQUE,
                full_name   TEXT NOT NULL,
                contact     TEXT,
                created_at  TEXT NOT NULL DEFAULT (datetime('now'))
            )
        """)

        # Bookings table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                client_tg_id    INTEGER,
                client_name     TEXT NOT NULL,
                contact         TEXT,
                service_id      INTEGER NOT NULL,
                service_name    TEXT NOT NULL,
                booking_date    TEXT NOT NULL,
                booking_time    TEXT NOT NULL,
                status          TEXT NOT NULL DEFAULT 'active',
                reminder_sent   INTEGER NOT NULL DEFAULT 0,
                created_at      TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (service_id) REFERENCES services(id)
            )
        """)

        await db.commit()

        # Seed default services if table is empty
        cursor = await db.execute("SELECT COUNT(*) FROM services")
        row = await cursor.fetchone()
        if row[0] == 0:
            await db.executemany(
                "INSERT INTO services (name, duration) VALUES (?, ?)",
                DEFAULT_SERVICES
            )
            await db.commit()
            logger.info("Default services seeded.")


# ═══════════════════════════════════════════════════════════════════════════════
# USERS
# ═══════════════════════════════════════════════════════════════════════════════

async def get_user(tg_id: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def create_user(tg_id: int, username: str, full_name: str, role: str = ROLE_CLIENT) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (tg_id, username, full_name, role) VALUES (?, ?, ?, ?)",
            (tg_id, username, full_name, role)
        )
        await db.commit()


async def update_user_role(tg_id: int, role: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET role = ? WHERE tg_id = ?", (role, tg_id))
        await db.commit()


async def get_all_users() -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM users ORDER BY created_at DESC")
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


# ═══════════════════════════════════════════════════════════════════════════════
# OWNERS
# ═══════════════════════════════════════════════════════════════════════════════

async def get_owner(tg_id: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM owners WHERE tg_id = ?", (tg_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def get_any_owner() -> Optional[Dict[str, Any]]:
    """Return the first registered owner (if any)."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM owners LIMIT 1")
        row = await cursor.fetchone()
        return dict(row) if row else None


async def create_owner(tg_id: int, business_name: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        # 1. Ensure user exists in users table first
        await db.execute(
            "INSERT OR IGNORE INTO users (tg_id, role) VALUES (?, ?)",
            (tg_id, ROLE_OWNER)
        )
        # 2. Update role if user already existed
        await db.execute(
            "UPDATE users SET role = ? WHERE tg_id = ?",
            (ROLE_OWNER, tg_id)
        )
        # 3. Add to owners table
        await db.execute(
            "INSERT OR REPLACE INTO owners (tg_id, business_name) VALUES (?, ?)",
            (tg_id, business_name)
        )
        await db.commit()


async def update_owner_business(tg_id: int, business_name: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE owners SET business_name = ? WHERE tg_id = ?",
            (business_name, tg_id)
        )
        await db.commit()


async def update_owner_schedule(tg_id: int, schedule_info: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE owners SET schedule_info = ? WHERE tg_id = ?",
            (schedule_info, tg_id)
        )
        await db.commit()


async def toggle_owner_notifications(tg_id: int) -> bool:
    """Toggle notifications and return new state."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT notifications FROM owners WHERE tg_id = ?", (tg_id,))
        row = await cursor.fetchone()
        new_val = 0 if row["notifications"] == 1 else 1
        await db.execute("UPDATE owners SET notifications = ? WHERE tg_id = ?", (new_val, tg_id))
        await db.commit()
        return bool(new_val)


# ═══════════════════════════════════════════════════════════════════════════════
# SERVICES
# ═══════════════════════════════════════════════════════════════════════════════

async def get_services(active_only: bool = True) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if active_only:
            cursor = await db.execute("SELECT * FROM services WHERE is_active = 1 ORDER BY id")
        else:
            cursor = await db.execute("SELECT * FROM services ORDER BY id")
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_service(service_id: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM services WHERE id = ?", (service_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def add_service(name: str, duration: int = 60) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO services (name, duration) VALUES (?, ?)", (name, duration)
        )
        await db.commit()
        return cursor.lastrowid


async def update_service(service_id: int, name: str, duration: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE services SET name = ?, duration = ? WHERE id = ?",
            (name, duration, service_id)
        )
        await db.commit()


async def delete_service(service_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE services SET is_active = 0 WHERE id = ?", (service_id,))
        await db.commit()


# ═══════════════════════════════════════════════════════════════════════════════
# CLIENTS
# ═══════════════════════════════════════════════════════════════════════════════

async def upsert_client(tg_id: Optional[int], full_name: str, contact: Optional[str]) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        if tg_id:
            cursor = await db.execute("SELECT id FROM clients WHERE tg_id = ?", (tg_id,))
            row = await cursor.fetchone()
            if row:
                await db.execute(
                    "UPDATE clients SET full_name = ?, contact = ? WHERE tg_id = ?",
                    (full_name, contact, tg_id)
                )
                await db.commit()
                return row[0]
        cursor = await db.execute(
            "INSERT INTO clients (tg_id, full_name, contact) VALUES (?, ?, ?)",
            (tg_id, full_name, contact)
        )
        await db.commit()
        return cursor.lastrowid


async def get_all_clients() -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT c.*, COUNT(b.id) as total_bookings "
            "FROM clients c LEFT JOIN bookings b ON c.tg_id = b.client_tg_id "
            "GROUP BY c.id ORDER BY c.created_at DESC"
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_client_bookings(tg_id: int) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM bookings WHERE client_tg_id = ? ORDER BY booking_date DESC, booking_time DESC",
            (tg_id,)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


# ═══════════════════════════════════════════════════════════════════════════════
# BOOKINGS
# ═══════════════════════════════════════════════════════════════════════════════

async def create_booking(
    client_tg_id: Optional[int],
    client_name: str,
    contact: Optional[str],
    service_id: int,
    service_name: str,
    booking_date: str,
    booking_time: str,
) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            """INSERT INTO bookings
               (client_tg_id, client_name, contact, service_id, service_name, booking_date, booking_time)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (client_tg_id, client_name, contact, service_id, service_name, booking_date, booking_time)
        )
        await db.commit()
        return cursor.lastrowid


async def get_bookings_today() -> List[Dict[str, Any]]:
    today = date.today().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM bookings WHERE booking_date = ? AND status = 'active' ORDER BY booking_time",
            (today,)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_bookings_by_date(booking_date: str) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM bookings WHERE booking_date = ? AND status = 'active' ORDER BY booking_time",
            (booking_date,)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_all_bookings() -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM bookings WHERE status = 'active' ORDER BY booking_date, booking_time"
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_booking(booking_id: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def delete_booking(booking_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
        await db.commit()


async def update_booking_time(booking_id: int, new_date: str, new_time: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE bookings SET booking_date = ?, booking_time = ? WHERE id = ?",
            (new_date, new_time, booking_id)
        )
        await db.commit()


async def get_booked_times(booking_date: str) -> List[str]:
    """Return list of already booked times for a given date."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT booking_time FROM bookings WHERE booking_date = ? AND status = 'active'",
            (booking_date,)
        )
        rows = await cursor.fetchall()
        return [r[0] for r in rows]


async def get_upcoming_bookings_for_reminder(hours_before: int) -> List[Dict[str, Any]]:
    """Return bookings that are ~hours_before hours away and reminder not yet sent."""
    from datetime import timedelta
    now = datetime.now()
    target = now + timedelta(hours=hours_before)
    target_date = target.date().isoformat()
    target_time = target.strftime("%H:00")
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """SELECT * FROM bookings
               WHERE booking_date = ? AND booking_time = ?
               AND status = 'active' AND reminder_sent = 0""",
            (target_date, target_time)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def mark_reminder_sent(booking_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE bookings SET reminder_sent = 1 WHERE id = ?", (booking_id,))
        await db.commit()


async def get_my_bookings(tg_id: int) -> List[Dict[str, Any]]:
    """Return active upcoming bookings for a client."""
    today = date.today().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """SELECT * FROM bookings
               WHERE client_tg_id = ? AND status = 'active' AND booking_date >= ?
               ORDER BY booking_date, booking_time""",
            (tg_id, today)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
