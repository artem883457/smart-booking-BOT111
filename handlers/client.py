"""
handlers/client.py — Client mode: menu, services info, my bookings
"""

import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from database.db import get_services, get_my_bookings, get_booking, delete_booking
from keyboards.keyboards import (
    client_menu_kb, services_list_kb, my_bookings_kb,
    my_booking_detail_kb, confirm_delete_kb, back_kb
)

logger = logging.getLogger(__name__)
router = Router()


# ── Client menu ───────────────────────────────────────────────────────────────

@router.callback_query(F.data == "mode:client")
async def client_mode_entry(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "👤 <b>Клиентский режим</b>\n\n"
        "Выберите действие:",
        reply_markup=client_menu_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "client:menu")
async def client_menu(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "👤 <b>Клиентский режим</b>\n\n"
        "Выберите действие:",
        reply_markup=client_menu_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


# ── Services info ─────────────────────────────────────────────────────────────

@router.callback_query(F.data == "client:services")
async def show_services(callback: CallbackQuery) -> None:
    services = await get_services()
    if not services:
        await callback.answer("Услуги пока не добавлены.", show_alert=True)
        return
    text = "💇 <b>Наши услуги</b>\n\n"
    for svc in services:
        text += f"• {svc['name']} — <i>{svc['duration']} мин.</i>\n"
    await callback.message.edit_text(
        text,
        reply_markup=services_list_kb(services),
        parse_mode="HTML"
    )
    await callback.answer()


# ── My bookings ───────────────────────────────────────────────────────────────

@router.callback_query(F.data == "client:my_bookings")
async def my_bookings(callback: CallbackQuery) -> None:
    bookings = await get_my_bookings(callback.from_user.id)
    if not bookings:
        await callback.message.edit_text(
            "📌 <b>Мои записи</b>\n\n"
            "У вас нет активных записей.",
            reply_markup=back_kb("client:menu"),
            parse_mode="HTML"
        )
        await callback.answer()
        return
    await callback.message.edit_text(
        "📌 <b>Мои записи</b>\n\n"
        "Нажмите на запись для подробностей:",
        reply_markup=my_bookings_kb(bookings),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("mybooking:"))
async def my_booking_detail(callback: CallbackQuery) -> None:
    booking_id = int(callback.data.split(":")[1])
    booking = await get_booking(booking_id)
    if not booking:
        await callback.answer("Запись не найдена.", show_alert=True)
        return
    text = (
        f"📋 <b>Детали записи</b>\n\n"
        f"👤 Имя: <b>{booking['client_name']}</b>\n"
        f"💇 Услуга: <b>{booking['service_name']}</b>\n"
        f"📅 Дата: <b>{booking['booking_date']}</b>\n"
        f"⏰ Время: <b>{booking['booking_time']}</b>\n"
    )
    if booking.get("contact"):
        text += f"📱 Контакт: <b>{booking['contact']}</b>\n"
    await callback.message.edit_text(
        text,
        reply_markup=my_booking_detail_kb(booking_id),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cancel_booking:"))
async def cancel_booking_confirm(callback: CallbackQuery) -> None:
    booking_id = int(callback.data.split(":")[1])
    await callback.message.edit_text(
        "⚠️ <b>Вы уверены, что хотите отменить запись?</b>",
        reply_markup=confirm_delete_kb(
            confirm_cb=f"cancel_booking_yes:{booking_id}",
            cancel_cb=f"mybooking:{booking_id}"
        ),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cancel_booking_yes:"))
async def cancel_booking_yes(callback: CallbackQuery) -> None:
    booking_id = int(callback.data.split(":")[1])
    await delete_booking(booking_id)
    await callback.message.edit_text(
        "✅ <b>Запись отменена.</b>",
        reply_markup=back_kb("client:my_bookings"),
        parse_mode="HTML"
    )
    await callback.answer("Запись отменена")


# ── Information ───────────────────────────────────────────────────────────────

@router.callback_query(F.data == "client:info")
async def client_info(callback: CallbackQuery) -> None:
    from database.db import get_any_owner
    owner = await get_any_owner()
    business_name = owner["business_name"] if owner else "Smart Booking"
    schedule = owner.get("schedule_info", "") if owner else ""

    text = (
        f"ℹ️ <b>Информация о бизнесе</b>\n\n"
        f"🏢 <b>{business_name}</b>\n"
    )
    if schedule:
        text += f"\n🕐 <b>Расписание:</b>\n{schedule}\n"
    text += "\n📅 Для записи нажмите «Запись онлайн»."

    await callback.message.edit_text(
        text,
        reply_markup=back_kb("client:menu"),
        parse_mode="HTML"
    )
    await callback.answer()
