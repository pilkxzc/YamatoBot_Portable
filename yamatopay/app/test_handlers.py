from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import CommandStart, Command
import logging

router = Router()
logger = logging.getLogger(__name__)

@router.message(CommandStart())
async def cmd_start(message: Message):
    logger.error(f"🚀 ТЕСТ СТАРТ ПРАЦЮЄ! Користувач: {message.from_user.id}")
    try:
        await message.answer("🚀 Привіт! Бот працює!", parse_mode=None)
        logger.error(f"✅ ПОВІДОМЛЕННЯ ВІДПРАВЛЕНО!")
    except Exception as e:
        logger.error(f"❌ ПОМИЛКА: {e}")

@router.message(Command("test"))
async def cmd_test(message: Message):
    logger.error(f"🧪 ТЕСТ КОМАНДА ПРАЦЮЄ!")
    await message.answer("✅ Тест команда працює!")

@router.message()
async def any_message(message: Message):
    logger.error(f"📨 БУДЬ-ЯКЕ ПОВІДОМЛЕННЯ: {message.text}")
    await message.answer(f"Отримав: {message.text}")