"""
handlers/owner_register.py — Owner registration flow
"""

import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database.db import get_owner, get_any_owner, create_owner, get_user
from keyboards.keyboards import main_menu_kb, owner_menu_kb, back_kb
from config import ROLE_OWNER

logger = logging.getLogger(__name__)
router = Router()


class OwnerRegisterStates(StatesGroup):
    waiting_business_name = State()


@router.callback_query(F.data == "mode:owner")
async def owner_mode_entry(callback: CallbackQuery, state: FSMContext) -> None:
    tg_id = callback.from_user.id

    # Check if this user is already the owner
    owner = await get_owner(tg_id)
    if owner:
        await callback.message.edit_text(
            f"👑 <b>Панель управления</b>\n\n"
            f"🏢 <b>{owner['business_name']}</b>\n\n"
            f"Добро пожаловать, владелец!",
            reply_markup=owner_menu_kb(),
            parse_mode="HTML"
        )
        await callback.answer()
        return

    # Check if owner role is assigned to this user
    user = await get_user(tg_id)
    if user and user["role"] == ROLE_OWNER:
        owner = await get_owner(tg_id)
        if owner:
            await callback.message.edit_text(
                f"👑 <b>Панель управления</b>\n\n"
                f"🏢 <b>{owner['business_name']}</b>",
                reply_markup=owner_menu_kb(),
                parse_mode="HTML"
            )
            await callback.answer()
            return

    # Check if any owner already exists
    existing_owner = await get_any_owner()
    if existing_owner and existing_owner["tg_id"] != tg_id:
        await callback.message.edit_text(
            "❌ <b>Доступ запрещён.</b>\n\n"
            "Эта панель доступна только владельцу бизнеса.",
            reply_markup=back_kb("back:main"),
            parse_mode="HTML"
        )
        await callback.answer("Доступ запрещён", show_alert=True)
        return

    # No owner yet — start registration
    await state.set_state(OwnerRegisterStates.waiting_business_name)
    await callback.message.edit_text(
        "👑 <b>Регистрация владельца бизнеса</b>\n\n"
        "Введите название вашего бизнеса:",
        reply_markup=back_kb("back:main"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(OwnerRegisterStates.waiting_business_name)
async def process_business_name(message: Message, state: FSMContext) -> None:
    business_name = message.text.strip()
    if not business_name:
        await message.answer("⚠️ Название не может быть пустым. Попробуйте ещё раз:")
        return

    await create_owner(tg_id=message.from_user.id, business_name=business_name)
    await state.clear()

    logger.info(f"Owner registered: {message.from_user.id} — {business_name}")

    await message.answer(
        f"✅ <b>Регистрация завершена!</b>\n\n"
        f"🏢 Бизнес: <b>{business_name}</b>\n"
        f"🆔 Ваш Telegram ID сохранён как владелец.\n\n"
        f"Добро пожаловать в панель управления!",
        reply_markup=owner_menu_kb(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "owner:menu")
async def back_to_owner_menu(callback: CallbackQuery, state: FSMContext) -> None:
    tg_id = callback.from_user.id
    owner = await get_owner(tg_id)
    if not owner:
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    await state.clear()
    await callback.message.edit_text(
        f"👑 <b>Панель управления</b>\n\n"
        f"🏢 <b>{owner['business_name']}</b>",
        reply_markup=owner_menu_kb(),
        parse_mode="HTML"
    )
    await callback.answer()
