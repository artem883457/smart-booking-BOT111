"""
handlers/owner.py — Owner panel: bookings, clients, services, settings
"""

import logging
from datetime import date
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database.db import (
    get_owner, get_bookings_today, get_all_bookings, get_booking,
    delete_booking, update_booking_time, get_booked_times,
    get_all_clients, get_client_bookings,
    get_services, get_service, add_service, update_service, delete_service,
    update_owner_business, update_owner_schedule, toggle_owner_notifications,
    get_all_users, update_user_role, get_user
)
from keyboards.keyboards import (
    owner_menu_kb, owner_bookings_menu_kb, owner_bookings_list_kb,
    owner_booking_detail_kb, edit_booking_time_kb,
    owner_clients_kb, owner_client_detail_kb,
    owner_services_kb, owner_service_detail_kb,
    owner_settings_kb, admins_kb,
    confirm_delete_kb, back_kb, calendar_kb
)
from config import ROLE_OWNER, ROLE_ADMIN, ROLE_CLIENT

logger = logging.getLogger(__name__)
router = Router()


# ── Access guard ──────────────────────────────────────────────────────────────

async def is_owner_or_admin(tg_id: int) -> bool:
    user = await get_user(tg_id)
    if not user:
        return False
    return user["role"] in (ROLE_OWNER, ROLE_ADMIN)


async def is_owner(tg_id: int) -> bool:
    owner = await get_owner(tg_id)
    return owner is not None


# ═══════════════════════════════════════════════════════════════════════════════
# BOOKINGS
# ═══════════════════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "owner:bookings")
async def owner_bookings(callback: CallbackQuery) -> None:
    if not await is_owner_or_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    await callback.message.edit_text(
        "📅 <b>Управление записями</b>\n\nВыберите раздел:",
        reply_markup=owner_bookings_menu_kb(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "owner_bookings:today")
async def bookings_today(callback: CallbackQuery) -> None:
    if not await is_owner_or_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    bookings = await get_bookings_today()
    today = date.today().isoformat()
    if not bookings:
        await callback.message.edit_text(
            f"📅 <b>Записи на сегодня ({today})</b>\n\n"
            f"Записей нет.",
            reply_markup=back_kb("owner:bookings"),
            parse_mode="HTML"
        )
        await callback.answer()
        return

    text = f"📅 <b>Записи на сегодня ({today})</b>\n\n"
    for b in bookings:
        text += (
            f"⏰ <b>{b['booking_time']}</b>\n"
            f"👤 {b['client_name']}\n"
            f"💇 {b['service_name']}\n"
            f"{'📱 ' + b['contact'] if b.get('contact') else ''}\n\n"
        )
    await callback.message.edit_text(
        text,
        reply_markup=owner_bookings_list_kb(bookings, back_cb="owner:bookings"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "owner_bookings:all")
async def bookings_all(callback: CallbackQuery) -> None:
    if not await is_owner_or_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    bookings = await get_all_bookings()
    if not bookings:
        await callback.message.edit_text(
            "📋 <b>Все записи</b>\n\nЗаписей нет.",
            reply_markup=back_kb("owner:bookings"),
            parse_mode="HTML"
        )
        await callback.answer()
        return
    await callback.message.edit_text(
        f"📋 <b>Все активные записи ({len(bookings)})</b>\n\nВыберите запись:",
        reply_markup=owner_bookings_list_kb(bookings, back_cb="owner:bookings"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("owner_booking_detail:"))
async def owner_booking_detail(callback: CallbackQuery) -> None:
    if not await is_owner_or_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    booking_id = int(callback.data.split(":")[1])
    booking = await get_booking(booking_id)
    if not booking:
        await callback.answer("Запись не найдена.", show_alert=True)
        return
    text = (
        f"📋 <b>Запись #{booking_id}</b>\n\n"
        f"👤 Клиент: <b>{booking['client_name']}</b>\n"
        f"💇 Услуга: <b>{booking['service_name']}</b>\n"
        f"📅 Дата: <b>{booking['booking_date']}</b>\n"
        f"⏰ Время: <b>{booking['booking_time']}</b>\n"
    )
    if booking.get("contact"):
        text += f"📱 Контакт: <b>{booking['contact']}</b>\n"
    await callback.message.edit_text(
        text,
        reply_markup=owner_booking_detail_kb(booking_id),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("owner_del_booking:"))
async def owner_del_booking_confirm(callback: CallbackQuery) -> None:
    if not await is_owner_or_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    booking_id = int(callback.data.split(":")[1])
    await callback.message.edit_text(
        "⚠️ <b>Удалить эту запись?</b>",
        reply_markup=confirm_delete_kb(
            confirm_cb=f"owner_del_booking_yes:{booking_id}",
            cancel_cb=f"owner_booking_detail:{booking_id}"
        ),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("owner_del_booking_yes:"))
async def owner_del_booking_yes(callback: CallbackQuery) -> None:
    booking_id = int(callback.data.split(":")[1])
    await delete_booking(booking_id)
    await callback.message.edit_text(
        "✅ <b>Запись удалена.</b>",
        reply_markup=back_kb("owner_bookings:today"),
        parse_mode="HTML"
    )
    await callback.answer("Запись удалена")


@router.callback_query(F.data.startswith("owner_edit_booking:"))
async def owner_edit_booking(callback: CallbackQuery) -> None:
    if not await is_owner_or_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    booking_id = int(callback.data.split(":")[1])
    booking = await get_booking(booking_id)
    if not booking:
        await callback.answer("Запись не найдена.", show_alert=True)
        return
    booked = await get_booked_times(booking["booking_date"])
    # Remove current booking's time from busy list
    if booking["booking_time"] in booked:
        booked.remove(booking["booking_time"])
    await callback.message.edit_text(
        f"✏️ <b>Изменить время записи #{booking_id}</b>\n\n"
        f"Текущее время: <b>{booking['booking_time']}</b>\n"
        f"Выберите новое время:",
        reply_markup=edit_booking_time_kb(booked, booking_id),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("owner_new_time:"))
async def owner_new_time(callback: CallbackQuery) -> None:
    parts = callback.data.split(":")
    booking_id = int(parts[1])
    new_time = parts[2]
    booking = await get_booking(booking_id)
    if not booking:
        await callback.answer("Запись не найдена.", show_alert=True)
        return
    await update_booking_time(booking_id, booking["booking_date"], new_time)
    await callback.message.edit_text(
        f"✅ <b>Время записи изменено!</b>\n\n"
        f"📅 Дата: <b>{booking['booking_date']}</b>\n"
        f"⏰ Новое время: <b>{new_time}</b>",
        reply_markup=back_kb("owner_bookings:today"),
        parse_mode="HTML"
    )
    await callback.answer("Время изменено!")


# ═══════════════════════════════════════════════════════════════════════════════
# CLIENTS
# ═══════════════════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "owner:clients")
async def owner_clients(callback: CallbackQuery) -> None:
    if not await is_owner_or_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    clients = await get_all_clients()
    if not clients:
        await callback.message.edit_text(
            "👥 <b>Клиенты</b>\n\nКлиентов пока нет.",
            reply_markup=back_kb("owner:menu"),
            parse_mode="HTML"
        )
        await callback.answer()
        return
    await callback.message.edit_text(
        f"👥 <b>Клиенты ({len(clients)})</b>\n\nВыберите клиента:",
        reply_markup=owner_clients_kb(clients),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("owner_client:"))
async def owner_client_detail(callback: CallbackQuery) -> None:
    if not await is_owner_or_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    client_id = int(callback.data.split(":")[1])
    clients = await get_all_clients()
    client = next((c for c in clients if c["id"] == client_id), None)
    if not client:
        await callback.answer("Клиент не найден.", show_alert=True)
        return
    text = (
        f"👤 <b>Клиент: {client['full_name']}</b>\n\n"
        f"📱 Контакт: {client.get('contact') or 'не указан'}\n"
        f"📅 Всего записей: <b>{client.get('total_bookings', 0)}</b>\n"
        f"🗓 Зарегистрирован: {client['created_at'][:10]}\n"
    )
    await callback.message.edit_text(
        text,
        reply_markup=owner_client_detail_kb(client.get("tg_id")),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("owner_client_history:"))
async def owner_client_history(callback: CallbackQuery) -> None:
    if not await is_owner_or_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    client_tg_id = int(callback.data.split(":")[1])
    bookings = await get_client_bookings(client_tg_id)
    if not bookings:
        await callback.answer("История записей пуста.", show_alert=True)
        return
    text = "📋 <b>История записей клиента:</b>\n\n"
    for b in bookings:
        status = "✅" if b["status"] == "active" else "❌"
        text += f"{status} {b['booking_date']} {b['booking_time']} — {b['service_name']}\n"
    await callback.message.edit_text(
        text,
        reply_markup=back_kb("owner:clients"),
        parse_mode="HTML"
    )
    await callback.answer()


# ═══════════════════════════════════════════════════════════════════════════════
# SERVICES
# ═══════════════════════════════════════════════════════════════════════════════

class ServiceStates(StatesGroup):
    adding_name = State()
    adding_duration = State()
    editing_name = State()
    editing_duration = State()


@router.callback_query(F.data == "owner:services")
async def owner_services(callback: CallbackQuery) -> None:
    if not await is_owner(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    services = await get_services(active_only=False)
    await callback.message.edit_text(
        "💇 <b>Управление услугами</b>\n\nВыберите услугу или добавьте новую:",
        reply_markup=owner_services_kb(services),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("owner_svc_detail:"))
async def owner_svc_detail(callback: CallbackQuery) -> None:
    if not await is_owner(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    service_id = int(callback.data.split(":")[1])
    svc = await get_service(service_id)
    if not svc:
        await callback.answer("Услуга не найдена.", show_alert=True)
        return
    status = "✅ Активна" if svc["is_active"] else "❌ Неактивна"
    await callback.message.edit_text(
        f"💇 <b>{svc['name']}</b>\n\n"
        f"⏱ Длительность: <b>{svc['duration']} мин.</b>\n"
        f"Статус: {status}",
        reply_markup=owner_service_detail_kb(service_id),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "owner_svc:add")
async def owner_svc_add(callback: CallbackQuery, state: FSMContext) -> None:
    if not await is_owner(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    await state.set_state(ServiceStates.adding_name)
    await callback.message.edit_text(
        "➕ <b>Добавление услуги</b>\n\nВведите название услуги:",
        reply_markup=back_kb("owner:services"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(ServiceStates.adding_name)
async def svc_add_name(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    if not name:
        await message.answer("⚠️ Название не может быть пустым:")
        return
    await state.update_data(svc_name=name)
    await state.set_state(ServiceStates.adding_duration)
    await message.answer(
        f"Услуга: <b>{name}</b>\n\n"
        f"⏱ Введите длительность в минутах (например: 60):",
        parse_mode="HTML"
    )


@router.message(ServiceStates.adding_duration)
async def svc_add_duration(message: Message, state: FSMContext) -> None:
    try:
        duration = int(message.text.strip())
        if duration <= 0:
            raise ValueError
    except ValueError:
        await message.answer("⚠️ Введите корректное число минут (например: 60):")
        return
    data = await state.get_data()
    await add_service(data["svc_name"], duration)
    await state.clear()
    await message.answer(
        f"✅ <b>Услуга добавлена!</b>\n\n"
        f"💇 {data['svc_name']} — {duration} мин.",
        reply_markup=back_kb("owner:services"),
        parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("owner_svc_edit:"))
async def owner_svc_edit(callback: CallbackQuery, state: FSMContext) -> None:
    if not await is_owner(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    service_id = int(callback.data.split(":")[1])
    svc = await get_service(service_id)
    await state.update_data(edit_svc_id=service_id)
    await state.set_state(ServiceStates.editing_name)
    await callback.message.edit_text(
        f"✏️ <b>Редактирование услуги</b>\n\n"
        f"Текущее название: <b>{svc['name']}</b>\n\n"
        f"Введите новое название (или отправьте «-» чтобы оставить прежнее):",
        reply_markup=back_kb("owner:services"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(ServiceStates.editing_name)
async def svc_edit_name(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    svc = await get_service(data["edit_svc_id"])
    new_name = message.text.strip()
    if new_name == "-":
        new_name = svc["name"]
    await state.update_data(edit_svc_name=new_name)
    await state.set_state(ServiceStates.editing_duration)
    await message.answer(
        f"Название: <b>{new_name}</b>\n\n"
        f"Текущая длительность: <b>{svc['duration']} мин.</b>\n"
        f"Введите новую длительность (или «-» чтобы оставить прежнюю):",
        parse_mode="HTML"
    )


@router.message(ServiceStates.editing_duration)
async def svc_edit_duration(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    svc = await get_service(data["edit_svc_id"])
    text = message.text.strip()
    if text == "-":
        duration = svc["duration"]
    else:
        try:
            duration = int(text)
            if duration <= 0:
                raise ValueError
        except ValueError:
            await message.answer("⚠️ Введите корректное число минут или «-»:")
            return
    await update_service(data["edit_svc_id"], data["edit_svc_name"], duration)
    await state.clear()
    await message.answer(
        f"✅ <b>Услуга обновлена!</b>\n\n"
        f"💇 {data['edit_svc_name']} — {duration} мин.",
        reply_markup=back_kb("owner:services"),
        parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("owner_svc_del:"))
async def owner_svc_del_confirm(callback: CallbackQuery) -> None:
    if not await is_owner(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    service_id = int(callback.data.split(":")[1])
    await callback.message.edit_text(
        "⚠️ <b>Удалить эту услугу?</b>",
        reply_markup=confirm_delete_kb(
            confirm_cb=f"owner_svc_del_yes:{service_id}",
            cancel_cb=f"owner_svc_detail:{service_id}"
        ),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("owner_svc_del_yes:"))
async def owner_svc_del_yes(callback: CallbackQuery) -> None:
    service_id = int(callback.data.split(":")[1])
    await delete_service(service_id)
    await callback.message.edit_text(
        "✅ <b>Услуга удалена.</b>",
        reply_markup=back_kb("owner:services"),
        parse_mode="HTML"
    )
    await callback.answer("Услуга удалена")


# ═══════════════════════════════════════════════════════════════════════════════
# SETTINGS
# ═══════════════════════════════════════════════════════════════════════════════

class SettingsStates(StatesGroup):
    changing_business_name = State()
    changing_schedule = State()
    adding_admin = State()


@router.callback_query(F.data == "owner:settings")
async def owner_settings(callback: CallbackQuery) -> None:
    if not await is_owner(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    owner = await get_owner(callback.from_user.id)
    await callback.message.edit_text(
        f"⚙️ <b>Настройки</b>\n\n"
        f"🏢 Бизнес: <b>{owner['business_name']}</b>\n"
        f"🔔 Уведомления: {'ВКЛ' if owner['notifications'] else 'ВЫКЛ'}",
        reply_markup=owner_settings_kb(bool(owner["notifications"])),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "settings:business_name")
async def settings_business_name(callback: CallbackQuery, state: FSMContext) -> None:
    if not await is_owner(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    await state.set_state(SettingsStates.changing_business_name)
    await callback.message.edit_text(
        "🏢 <b>Изменение названия бизнеса</b>\n\nВведите новое название:",
        reply_markup=back_kb("owner:settings"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(SettingsStates.changing_business_name)
async def settings_business_name_save(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    if not name:
        await message.answer("⚠️ Название не может быть пустым:")
        return
    await update_owner_business(message.from_user.id, name)
    await state.clear()
    await message.answer(
        f"✅ <b>Название бизнеса обновлено!</b>\n\n🏢 {name}",
        reply_markup=back_kb("owner:settings"),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "settings:schedule")
async def settings_schedule(callback: CallbackQuery, state: FSMContext) -> None:
    if not await is_owner(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    await state.set_state(SettingsStates.changing_schedule)
    await callback.message.edit_text(
        "🕐 <b>Изменение расписания</b>\n\n"
        "Введите расписание работы (например: Пн-Пт 9:00-18:00, Сб 10:00-15:00):",
        reply_markup=back_kb("owner:settings"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(SettingsStates.changing_schedule)
async def settings_schedule_save(message: Message, state: FSMContext) -> None:
    schedule = message.text.strip()
    await update_owner_schedule(message.from_user.id, schedule)
    await state.clear()
    await message.answer(
        f"✅ <b>Расписание обновлено!</b>\n\n🕐 {schedule}",
        reply_markup=back_kb("owner:settings"),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "settings:toggle_notif")
async def settings_toggle_notif(callback: CallbackQuery) -> None:
    if not await is_owner(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    new_state = await toggle_owner_notifications(callback.from_user.id)
    owner = await get_owner(callback.from_user.id)
    status = "включены" if new_state else "отключены"
    await callback.message.edit_text(
        f"⚙️ <b>Настройки</b>\n\n"
        f"🏢 Бизнес: <b>{owner['business_name']}</b>\n"
        f"🔔 Уведомления: {'ВКЛ' if new_state else 'ВЫКЛ'}",
        reply_markup=owner_settings_kb(new_state),
        parse_mode="HTML"
    )
    await callback.answer(f"Уведомления {status}")


@router.callback_query(F.data == "settings:admins")
async def settings_admins(callback: CallbackQuery) -> None:
    if not await is_owner(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    users = await get_all_users()
    admins = [u for u in users if u["role"] == ROLE_ADMIN]
    await callback.message.edit_text(
        f"👥 <b>Администраторы ({len(admins)})</b>\n\n"
        f"Нажмите на администратора, чтобы удалить его.",
        reply_markup=admins_kb(admins),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "settings:add_admin")
async def settings_add_admin(callback: CallbackQuery, state: FSMContext) -> None:
    if not await is_owner(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    await state.set_state(SettingsStates.adding_admin)
    await callback.message.edit_text(
        "➕ <b>Добавление администратора</b>\n\n"
        "Введите Telegram ID пользователя, которого хотите назначить администратором:",
        reply_markup=back_kb("settings:admins"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(SettingsStates.adding_admin)
async def settings_add_admin_save(message: Message, state: FSMContext) -> None:
    try:
        admin_tg_id = int(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Введите корректный Telegram ID (число):")
        return
    user = await get_user(admin_tg_id)
    if not user:
        await message.answer(
            "⚠️ Пользователь не найден. Убедитесь, что он запустил бота.",
            reply_markup=back_kb("settings:admins")
        )
        await state.clear()
        return
    await update_user_role(admin_tg_id, ROLE_ADMIN)
    await state.clear()
    name = user.get("full_name") or user.get("username") or str(admin_tg_id)
    await message.answer(
        f"✅ <b>{name}</b> назначен администратором.",
        reply_markup=back_kb("settings:admins"),
        parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("admin_remove:"))
async def admin_remove(callback: CallbackQuery) -> None:
    if not await is_owner(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    admin_tg_id = int(callback.data.split(":")[1])
    await update_user_role(admin_tg_id, ROLE_CLIENT)
    await callback.answer("Администратор удалён", show_alert=True)
    # Refresh list
    users = await get_all_users()
    admins = [u for u in users if u["role"] == ROLE_ADMIN]
    await callback.message.edit_text(
        f"👥 <b>Администраторы ({len(admins)})</b>\n\n"
        f"Нажмите на администратора, чтобы удалить его.",
        reply_markup=admins_kb(admins),
        parse_mode="HTML"
    )


# ── Noop ──────────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "noop")
async def noop(callback: CallbackQuery) -> None:
    await callback.answer()
