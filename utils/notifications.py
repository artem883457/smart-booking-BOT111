"""
utils/notifications.py — Reminder scheduler using APScheduler
"""

import logging
from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from database.db import get_upcoming_bookings_for_reminder, mark_reminder_sent, get_any_owner
from config import REMINDER_HOURS

logger = logging.getLogger(__name__)


async def send_reminders(bot: Bot) -> None:
    """Check for upcoming bookings and send reminders to clients."""
    try:
        bookings = await get_upcoming_bookings_for_reminder(REMINDER_HOURS)
        for booking in bookings:
            if booking.get("client_tg_id"):
                text = (
                    f"🔔 <b>Напоминание о записи!</b>\n\n"
                    f"💇 Услуга: <b>{booking['service_name']}</b>\n"
                    f"📅 Дата: <b>{booking['booking_date']}</b>\n"
                    f"⏰ Время: <b>{booking['booking_time']}</b>\n\n"
                    f"Ждём вас! 😊"
                )
                try:
                    await bot.send_message(
                        booking["client_tg_id"],
                        text,
                        parse_mode="HTML"
                    )
                    await mark_reminder_sent(booking["id"])
                    logger.info(f"Reminder sent to {booking['client_tg_id']} for booking {booking['id']}")
                except Exception as e:
                    logger.warning(f"Could not send reminder to {booking['client_tg_id']}: {e}")
    except Exception as e:
        logger.error(f"Error in send_reminders: {e}")


def setup_scheduler(bot: Bot) -> AsyncIOScheduler:
    """Create and configure the APScheduler instance."""
    scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
    scheduler.add_job(
        send_reminders,
        trigger="interval",
        minutes=60,
        args=[bot],
        id="reminder_job",
        replace_existing=True,
    )
    return scheduler
