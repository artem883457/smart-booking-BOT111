"""
main.py — Smart Booking Bot Entry Point
"""

import asyncio
import logging
import os
import sys

# Ensure the project root is in sys.path for robust imports
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN, DB_PATH, OWNER_ID
from database.db import init_db, get_owner, create_owner
from handlers import start, client, booking, owner, owner_register
from utils.logger import setup_logging
from utils.notifications import setup_scheduler

logger = logging.getLogger(__name__)


async def on_startup(bot: Bot) -> None:
    """Actions to perform on bot startup."""
    # Ensure DB directory exists
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    await init_db()
    logger.info("Database initialised.")

    # Auto-register pre-defined owner (Robust Check)
    if OWNER_ID:
        try:
            await create_owner(OWNER_ID, "Smart Booking")
            logger.info(f"Owner {OWNER_ID} verified/auto-registered.")
        except Exception as e:
            logger.error(f"Error auto-registering owner: {e}")

    me = await bot.get_me()
    logger.info(f"Bot started: @{me.username} (ID: {me.id})")


async def on_shutdown(bot: Bot) -> None:
    logger.info("Bot shutting down...")


async def main() -> None:
    setup_logging()

    if not BOT_TOKEN:
        logger.critical("BOT_TOKEN is not set! Please check your .env file.")
        return

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # ── Register routers (order matters) ─────────────────────────────────────
    dp.include_router(start.router)
    dp.include_router(owner_register.router)
    dp.include_router(client.router)
    dp.include_router(booking.router)
    dp.include_router(owner.router)

    # ── Lifecycle hooks ───────────────────────────────────────────────────────
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # ── Scheduler ─────────────────────────────────────────────────────────────
    scheduler = setup_scheduler(bot)
    scheduler.start()
    logger.info("Reminder scheduler started.")

    # ── Start polling ─────────────────────────────────────────────────────────
    logger.info("Starting polling...")
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        scheduler.shutdown(wait=False)
        await bot.session.close()
        logger.info("Bot stopped.")


if __name__ == "__main__":
    asyncio.run(main())
