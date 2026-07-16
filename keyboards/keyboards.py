"""
keyboards/keyboards.py — All Inline and Reply keyboards for Smart Booking Bot
"""

import calendar
from datetime import date, timedelta
from typing import List, Dict, Any

from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from config import TIME_SLOTS


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN MENU
# ═══════════════════════════════════════════════════════════════════════════════

def main_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="👤 Клиентский режим", callback_data="mode:client")
    builder.button(text="👑 Панель владельца бизнеса", callback_data="mode:owner")
    builder.adjust(1)
    return builder.as_markup()


# ═══════════════════════════════════════════════════════════════════════════════
# CLIENT MENU
# ═══════════════════════════════════════════════════════════════════════════════

def client_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📅 Запись онлайн", callback_data="client:book")
    builder.button(text="💇 Услуги", callback_data="client:services")
    builder.button(text="📌 Мои записи", callback_data="client:my_bookings")
    builder.button(text="ℹ️ Информация", callback_data="client:info")
    builder.button(text="🏠 Главное меню", callback_data="back:main")
    builder.adjust(2, 2, 1)
    return builder.as_markup()


# ═══════════════════════════════════════════════════════════════════════════════
# CALENDAR
# ═══════════════════════════════════════════════════════════════════════════════

def calendar_kb(year: int = None, month: int = None) -> InlineKeyboardMarkup:
    """Build an inline calendar showing only day numbers (no month label)."""
    today = date.today()
    if year is None:
        year = today.year
    if month is None:
        month = today.month

    builder = InlineKeyboardBuilder()

    # Day-of-week header
    days_header = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    for d in days_header:
        builder.button(text=d, callback_data="calendar:ignore")

    # Calendar days
    cal = calendar.monthcalendar(year, month)
    for week in cal:
        for day in week:
            if day == 0:
                builder.button(text=" ", callback_data="calendar:ignore")
            else:
                day_date = date(year, month, day)
                if day_date < today:
                    builder.button(text=f"·{day}·", callback_data="calendar:ignore")
                else:
                    builder.button(
                        text=str(day),
                        callback_data=f"date:{day_date.isoformat()}"
                    )

    # Navigation
    prev_month = date(year, month, 1) - timedelta(days=1)
    next_month = date(year, month, 28) + timedelta(days=4)
    next_month = next_month.replace(day=1)

    builder.button(
        text="◀️",
        callback_data=f"cal_nav:{prev_month.year}:{prev_month.month}"
    )
    builder.button(
        text=f"{month:02d}/{year}",
        callback_data="calendar:ignore"
    )
    builder.button(
        text="▶️",
        callback_data=f"cal_nav:{next_month.year}:{next_month.month}"
    )
    builder.button(text="🔙 Назад", callback_data="client:book_back")

    builder.adjust(7)  # 7 columns for days
    return builder.as_markup()


# ═══════════════════════════════════════════════════════════════════════════════
# SERVICES
# ═══════════════════════════════════════════════════════════════════════════════

def services_kb(services: List[Dict[str, Any]], back_cb: str = "client:book") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for svc in services:
        builder.button(text=svc["name"], callback_data=f"service:{svc['id']}:{svc['name']}")
    builder.button(text="➕ Другая услуга", callback_data="service:custom")
    builder.button(text="🔙 Назад", callback_data=back_cb)
    builder.adjust(2)
    return builder.as_markup()


def services_list_kb(services: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """Read-only services list for client info."""
    builder = InlineKeyboardBuilder()
    for svc in services:
        builder.button(text=f"{svc['name']} ({svc['duration']} мин)", callback_data="noop")
    builder.button(text="🔙 Назад", callback_data="client:menu")
    builder.adjust(1)
    return builder.as_markup()


# ═══════════════════════════════════════════════════════════════════════════════
# TIME SLOTS
# ═══════════════════════════════════════════════════════════════════════════════

def time_slots_kb(booked_times: List[str] = None) -> InlineKeyboardMarkup:
    booked_times = booked_times or []
    builder = InlineKeyboardBuilder()
    for slot in TIME_SLOTS:
        if slot in booked_times:
            builder.button(text=f"❌ {slot}", callback_data="time:busy")
        else:
            builder.button(text=slot, callback_data=f"time:{slot}")
    builder.button(text="🔙 Назад", callback_data="booking:back_to_service")
    builder.adjust(3)
    return builder.as_markup()


# ═══════════════════════════════════════════════════════════════════════════════
# CONTACT
# ═══════════════════════════════════════════════════════════════════════════════

def contact_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="📞 Номер телефона", request_contact=True)
    builder.button(text="🔗 Username Telegram")
    builder.button(text="⏭ Пропустить")
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=True)


def remove_kb() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()


# ═══════════════════════════════════════════════════════════════════════════════
# BOOKING CONFIRMATION
# ═══════════════════════════════════════════════════════════════════════════════

def booking_confirm_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Подтвердить", callback_data="booking:confirm")
    builder.button(text="❌ Отменить", callback_data="booking:cancel")
    builder.adjust(2)
    return builder.as_markup()


# ═══════════════════════════════════════════════════════════════════════════════
# MY BOOKINGS
# ═══════════════════════════════════════════════════════════════════════════════

def my_bookings_kb(bookings: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for b in bookings:
        label = f"📅 {b['booking_date']} {b['booking_time']} — {b['service_name']}"
        builder.button(text=label, callback_data=f"mybooking:{b['id']}")
    builder.button(text="🔙 Назад", callback_data="client:menu")
    builder.adjust(1)
    return builder.as_markup()


def my_booking_detail_kb(booking_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Отменить запись", callback_data=f"cancel_booking:{booking_id}")
    builder.button(text="🔙 Назад", callback_data="client:my_bookings")
    builder.adjust(1)
    return builder.as_markup()


# ═══════════════════════════════════════════════════════════════════════════════
# OWNER PANEL
# ═══════════════════════════════════════════════════════════════════════════════

def owner_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📅 Записи", callback_data="owner:bookings")
    builder.button(text="👥 Клиенты", callback_data="owner:clients")
    builder.button(text="💇 Услуги", callback_data="owner:services")
    builder.button(text="⚙️ Настройки", callback_data="owner:settings")
    builder.button(text="🏠 Главное меню", callback_data="back:main")
    builder.adjust(2, 2, 1)
    return builder.as_markup()


# ── Owner Bookings ────────────────────────────────────────────────────────────

def owner_bookings_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📆 Сегодня", callback_data="owner_bookings:today")
    builder.button(text="📋 Все записи", callback_data="owner_bookings:all")
    builder.button(text="🔙 Назад", callback_data="owner:menu")
    builder.adjust(2, 1)
    return builder.as_markup()


def owner_booking_detail_kb(booking_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✏️ Изменить время", callback_data=f"owner_edit_booking:{booking_id}")
    builder.button(text="🗑 Удалить", callback_data=f"owner_del_booking:{booking_id}")
    builder.button(text="🔙 Назад", callback_data="owner_bookings:today")
    builder.adjust(2, 1)
    return builder.as_markup()


def owner_bookings_list_kb(bookings: List[Dict[str, Any]], back_cb: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for b in bookings:
        label = f"⏰ {b['booking_time']} | {b['client_name']} | {b['service_name']}"
        builder.button(text=label, callback_data=f"owner_booking_detail:{b['id']}")
    builder.button(text="🔙 Назад", callback_data=back_cb)
    builder.adjust(1)
    return builder.as_markup()


# ── Owner Clients ─────────────────────────────────────────────────────────────

def owner_clients_kb(clients: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for c in clients:
        label = f"👤 {c['full_name']} ({c.get('total_bookings', 0)} зап.)"
        builder.button(text=label, callback_data=f"owner_client:{c['id']}")
    builder.button(text="🔙 Назад", callback_data="owner:menu")
    builder.adjust(1)
    return builder.as_markup()


def owner_client_detail_kb(client_tg_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if client_tg_id:
        builder.button(text="📋 История записей", callback_data=f"owner_client_history:{client_tg_id}")
    builder.button(text="🔙 Назад", callback_data="owner:clients")
    builder.adjust(1)
    return builder.as_markup()


# ── Owner Services ────────────────────────────────────────────────────────────

def owner_services_kb(services: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for svc in services:
        builder.button(text=svc["name"], callback_data=f"owner_svc_detail:{svc['id']}")
    builder.button(text="➕ Добавить услугу", callback_data="owner_svc:add")
    builder.button(text="🔙 Назад", callback_data="owner:menu")
    builder.adjust(2)
    return builder.as_markup()


def owner_service_detail_kb(service_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✏️ Изменить", callback_data=f"owner_svc_edit:{service_id}")
    builder.button(text="🗑 Удалить", callback_data=f"owner_svc_del:{service_id}")
    builder.button(text="🔙 Назад", callback_data="owner:services")
    builder.adjust(2, 1)
    return builder.as_markup()


# ── Owner Settings ────────────────────────────────────────────────────────────

def owner_settings_kb(notifications_on: bool) -> InlineKeyboardMarkup:
    notif_text = "🔔 Уведомления: ВКЛ" if notifications_on else "🔕 Уведомления: ВЫКЛ"
    builder = InlineKeyboardBuilder()
    builder.button(text="🏢 Изменить название бизнеса", callback_data="settings:business_name")
    builder.button(text="🕐 Изменить расписание", callback_data="settings:schedule")
    builder.button(text=notif_text, callback_data="settings:toggle_notif")
    builder.button(text="👥 Управление администраторами", callback_data="settings:admins")
    builder.button(text="🔙 Назад", callback_data="owner:menu")
    builder.adjust(1)
    return builder.as_markup()


# ── Admin management ──────────────────────────────────────────────────────────

def admins_kb(admins: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for a in admins:
        name = a.get("full_name") or a.get("username") or str(a["tg_id"])
        builder.button(text=f"👤 {name}", callback_data=f"admin_remove:{a['tg_id']}")
    builder.button(text="➕ Добавить администратора", callback_data="settings:add_admin")
    builder.button(text="🔙 Назад", callback_data="owner:settings")
    builder.adjust(1)
    return builder.as_markup()


# ── Edit booking time ─────────────────────────────────────────────────────────

def edit_booking_time_kb(booked_times: List[str], booking_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for slot in TIME_SLOTS:
        if slot in booked_times:
            builder.button(text=f"❌ {slot}", callback_data="time:busy")
        else:
            builder.button(text=slot, callback_data=f"owner_new_time:{booking_id}:{slot}")
    builder.button(text="🔙 Назад", callback_data=f"owner_booking_detail:{booking_id}")
    builder.adjust(3)
    return builder.as_markup()


# ── Confirm delete ────────────────────────────────────────────────────────────

def confirm_delete_kb(confirm_cb: str, cancel_cb: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Да, удалить", callback_data=confirm_cb)
    builder.button(text="❌ Отмена", callback_data=cancel_cb)
    builder.adjust(2)
    return builder.as_markup()


# ── Back button ───────────────────────────────────────────────────────────────

def back_kb(callback_data: str, text: str = "🔙 Назад") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text=text, callback_data=callback_data)
    return builder.as_markup()
