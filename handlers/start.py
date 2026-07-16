"""
handlers/start.py — /start command and main menu
"""

import logging
from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from database.db import get_user, create_user, get_owner
from keyboards.keyboards import main_menu_kb
from config import ROLE_OWNER, ROLE_ADMIN

logger = logging.getLogger(__name__)
router = Router()

WELCOME_TEXT = (
    "✨ <b>Добро пожаловать в Smart Booking</b> ✨\n\n"
    "Ваш помощник для удобной записи клиентов и управления бизнесом.\n\n"
    "Выберите режим работы:"
)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()

    # Register user if not exists
    user = await get_user(message.from_user.id)
    if not user:
        await create_user(
            tg_id=message.from_user.id,
            username=message.from_user.username or "",
            full_name=message.from_user.full_name or "",
        )
        logger.info(f"New user registered: {message.from_user.id}")

    await message.answer(
        WELCOME_TEXT,
        reply_markup=main_menu_kb(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "back:main")
async def back_to_main(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        WELCOME_TEXT,
        reply_markup=main_menu_kb(),
        parse_mode="HTML"
    )
    await callback.answer()
