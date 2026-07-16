"""
handlers/booking.py — Full booking flow with FSM
"""

import logging
from datetime import date
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database.db import (
    get_services, get_booked_times, create_booking,
    upsert_client, get_any_owner, get_owner
)
from keyboards.keyboards import (
    calendar_kb, services_kb, time_slots_kb, contact_kb,
    booking_confirm_kb, client_menu_kb, back_kb, remove_kb
)

logger = logging.getLogger(__name__)
router = Router()


class BookingStates(StatesGroup):
    choosing_date = State()
    choosing_service = State()
    choosing_time = State()
    entering_name = State()
    entering_contact = State()
    confirming = State()


# ── Entry point ───────────────────────────────────────────────────────────────

@router.callback_query(F.data == "client:book")
async def start_booking(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(BookingStates.choosing_date)
    today = date.today()
    await callback.message.edit_text(
        "📅 <b>Выберите дату записи:</b>",
        reply_markup=calendar_kb(today.year, today.month),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "client:book_back")
async def book_back(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "👤 <b>Клиентский режим</b>\n\nВыберите действие:",
        reply_markup=client_menu_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


# ── Calendar navigation ───────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("cal_nav:"))
async def calendar_navigate(callback: CallbackQuery, state: FSMContext) -> None:
    _, year, month = callback.data.split(":")
    await callback.message.edit_reply_markup(
        reply_markup=calendar_kb(int(year), int(month))
    )
    await callback.answer()


@router.callback_query(F.data == "calendar:ignore")
async def calendar_ignore(callback: CallbackQuery) -> None:
    await callback.answer()


# ── Date selected ─────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("date:"))
async def date_selected(callback: CallbackQuery, state: FSMContext) -> None:
    selected_date = callback.data.split(":", 1)[1]
    await state.update_data(booking_date=selected_date)
    await state.set_state(BookingStates.choosing_service)

    services = await get_services()
    await callback.message.edit_text(
        f"📅 Дата: <b>{selected_date}</b>\n\n"
        f"💇 <b>Выберите услугу:</b>",
        reply_markup=services_kb(services, back_cb="client:book"),
        parse_mode="HTML"
    )
    await callback.answer()


# ── Service selected ──────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("service:"))
async def service_selected(callback: CallbackQuery, state: FSMContext) -> None:
    parts = callback.data.split(":", 2)

    if parts[1] == "custom":
        # Custom service — ask user to type it
        await state.update_data(service_id=0, service_name="➕ Другая услуга")
        data = await state.get_data()
        booked = await get_booked_times(data["booking_date"])
        await state.set_state(BookingStates.choosing_time)
        await callback.message.edit_text(
            f"📅 Дата: <b>{data['booking_date']}</b>\n"
            f"💇 Услуга: <b>Другая услуга</b>\n\n"
            f"⏰ <b>Выберите время:</b>",
            reply_markup=time_slots_kb(booked),
            parse_mode="HTML"
        )
        await callback.answer()
        return

    service_id = int(parts[1])
    service_name = parts[2] if len(parts) > 2 else "Услуга"

    await state.update_data(service_id=service_id, service_name=service_name)
    data = await state.get_data()
    booked = await get_booked_times(data["booking_date"])

    await state.set_state(BookingStates.choosing_time)
    await callback.message.edit_text(
        f"📅 Дата: <b>{data['booking_date']}</b>\n"
        f"💇 Услуга: <b>{service_name}</b>\n\n"
        f"⏰ <b>Выберите время:</b>",
        reply_markup=time_slots_kb(booked),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "booking:back_to_service")
async def back_to_service(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    services = await get_services()
    await state.set_state(BookingStates.choosing_service)
    await callback.message.edit_text(
        f"📅 Дата: <b>{data.get('booking_date', '')}</b>\n\n"
        f"💇 <b>Выберите услугу:</b>",
        reply_markup=services_kb(services, back_cb="client:book"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "time:busy")
async def time_busy(callback: CallbackQuery) -> None:
    await callback.answer("⛔ Это время уже занято. Выберите другое.", show_alert=True)


# ── Time selected ─────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("time:"))
async def time_selected(callback: CallbackQuery, state: FSMContext) -> None:
    time_slot = callback.data.split(":", 1)[1]
    if time_slot == "busy":
        return
    await state.update_data(booking_time=time_slot)
    await state.set_state(BookingStates.entering_name)

    data = await state.get_data()
    await callback.message.edit_text(
        f"📅 Дата: <b>{data['booking_date']}</b>\n"
        f"💇 Услуга: <b>{data['service_name']}</b>\n"
        f"⏰ Время: <b>{time_slot}</b>\n\n"
        f"👤 <b>Введите ваше имя:</b>",
        reply_markup=back_kb("booking:back_to_service"),
        parse_mode="HTML"
    )
    await callback.answer()


# ── Name entered ──────────────────────────────────────────────────────────────

@router.message(BookingStates.entering_name)
async def name_entered(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    if not name or len(name) < 2:
        await message.answer("⚠️ Пожалуйста, введите корректное имя (минимум 2 символа):")
        return

    await state.update_data(client_name=name)
    await state.set_state(BookingStates.entering_contact)

    await message.answer(
        f"👤 Имя: <b>{name}</b>\n\n"
        f"📱 <b>Оставьте контакт для связи:</b>\n\n"
        f"Выберите способ или пропустите:",
        reply_markup=contact_kb(),
        parse_mode="HTML"
    )


# ── Contact entered ───────────────────────────────────────────────────────────

@router.message(BookingStates.entering_contact, F.contact)
async def contact_phone(message: Message, state: FSMContext) -> None:
    phone = message.contact.phone_number
    await state.update_data(contact=f"📞 {phone}")
    await _show_confirmation(message, state)


@router.message(BookingStates.entering_contact, F.text == "🔗 Username Telegram")
async def contact_username_request(message: Message, state: FSMContext) -> None:
    await state.update_data(contact_type="username")
    await message.answer(
        "🔗 Введите ваш Telegram username (например: @username):",
        reply_markup=remove_kb()
    )


@router.message(BookingStates.entering_contact, F.text == "⏭ Пропустить")
async def contact_skip(message: Message, state: FSMContext) -> None:
    await state.update_data(contact=None)
    await _show_confirmation(message, state)


@router.message(BookingStates.entering_contact)
async def contact_text(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    text = message.text.strip()

    if data.get("contact_type") == "username":
        username = text if text.startswith("@") else f"@{text}"
        await state.update_data(contact=f"🔗 {username}", contact_type=None)
        await _show_confirmation(message, state)
    else:
        # Treat as phone number or other contact
        await state.update_data(contact=text)
        await _show_confirmation(message, state)


async def _show_confirmation(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    await state.set_state(BookingStates.confirming)

    text = (
        f"📋 <b>Подтвердите запись:</b>\n\n"
        f"👤 Имя: <b>{data['client_name']}</b>\n"
        f"💇 Услуга: <b>{data['service_name']}</b>\n"
        f"📅 Дата: <b>{data['booking_date']}</b>\n"
        f"⏰ Время: <b>{data['booking_time']}</b>\n"
    )
    if data.get("contact"):
        text += f"📱 Контакт: <b>{data['contact']}</b>\n"

    await message.answer(
        text,
        reply_markup=booking_confirm_kb(),
        parse_mode="HTML"
    )


# ── Confirm booking ───────────────────────────────────────────────────────────

@router.callback_query(F.data == "booking:confirm")
async def booking_confirm(callback: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    await state.clear()

    # Save client
    await upsert_client(
        tg_id=callback.from_user.id,
        full_name=data["client_name"],
        contact=data.get("contact")
    )

    # Create booking
    booking_id = await create_booking(
        client_tg_id=callback.from_user.id,
        client_name=data["client_name"],
        contact=data.get("contact"),
        service_id=data.get("service_id", 0),
        service_name=data["service_name"],
        booking_date=data["booking_date"],
        booking_time=data["booking_time"],
    )

    # Success message
    text = (
        f"✨ <b>Запись успешно создана!</b>\n\n"
        f"👤 Имя: <b>{data['client_name']}</b>\n"
        f"💇 Услуга: <b>{data['service_name']}</b>\n"
        f"📅 Дата: <b>{data['booking_date']}</b>\n"
        f"⏰ Время: <b>{data['booking_time']}</b>\n"
    )
    if data.get("contact"):
        text += f"📱 Контакт: <b>{data['contact']}</b>\n"

    await callback.message.edit_text(
        text,
        reply_markup=back_kb("client:menu"),
        parse_mode="HTML"
    )
    await callback.answer("✅ Запись создана!")

    # Notify owner
    owner = await get_any_owner()
    if owner and owner.get("notifications", 1):
        notif_text = (
            f"🔔 <b>Новая запись!</b>\n\n"
            f"👤 Клиент: <b>{data['client_name']}</b>\n"
            f"💇 Услуга: <b>{data['service_name']}</b>\n"
            f"📅 Дата: <b>{data['booking_date']}</b>\n"
            f"⏰ Время: <b>{data['booking_time']}</b>\n"
        )
        if data.get("contact"):
            notif_text += f"📱 Контакт: <b>{data['contact']}</b>\n"
        try:
            await bot.send_message(owner["tg_id"], notif_text, parse_mode="HTML")
        except Exception as e:
            logger.warning(f"Could not notify owner: {e}")


@router.callback_query(F.data == "booking:cancel")
async def booking_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "❌ <b>Запись отменена.</b>",
        reply_markup=back_kb("client:menu"),
        parse_mode="HTML"
    )
    await callback.answer("Запись отменена")
