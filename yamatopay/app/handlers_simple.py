from aiogram import Router,F, Bot
from aiogram.types import Message, CallbackQuery, InputFile, FSInputFile
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import app.keyboards as kb
import app.keyb_func  as kf
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, ChatMemberUpdated
import re
import logging
import database.requests as rq
import json
import os
from datetime import datetime, timedelta
from app.util import read_json_payment
from app.payment import get_url
from dotenv import load_dotenv

load_dotenv()
router = Router()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

WALLET = os.getenv("WALLET")

class ChatStates(StatesGroup):
    in_chat = State()
    input_promo = State()
    input_mail = State()
    admin_setid = State()
    admin_setusername = State()
    admin_setpromo = State()

# ════════════════════════════════════════════════════════════════
# [TARGET] COMMAND HANDLERS
# ════════════════════════════════════════════════════════════════

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """Handle /start command"""
    logger.info(f"User {message.from_user.id} started bot")
    
    try:
        welcome_text = (
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"👋 **Вітаємо, {message.from_user.first_name}!**\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "[TARGET] **Yamato Payment Bot**\n\n"
            "🔹 Оберіть дію з меню нижче:\n"
            "   [PAYMENT] **Оплата** - придбати підписку\n"
            "   ⭐ **Особистий кабінет** - інформація про підписку\n\n"
            "✨ **Після оплати ви отримаєте:**\n"
            "   [OK] Доступ до закритої Telegram групи\n"
            "   [OK] Доступ до Discord сервера\n"
            "   [OK] Підтримка 24/7\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        )
        
        await message.answer(welcome_text, reply_markup=kb.keyboard_main, parse_mode="Markdown")
        await state.set_state(ChatStates.in_chat)
        
        # Add user to database if not exists
        await rq.set_user(
            tg_id=message.from_user.id,
            user_name=message.from_user.full_name
        )
        
        logger.info(f"Successfully sent welcome message to {message.from_user.id}")
        
    except Exception as e:
        logger.error(f"Error in start command for {message.from_user.id}: {e}")
        await message.answer("[ERROR] Сталася помилка. Спробуйте пізніше.")


# ════════════════════════════════════════════════════════════════
# 🔘 BUTTON HANDLERS
# ════════════════════════════════════════════════════════════════

@router.message(F.text == "[PAYMENT] Оплата")
async def main_pay(message: Message, state: FSMContext):
    """Handle payment button"""
    logger.info(f"User {message.from_user.id} clicked payment button")
    
    try:
        payment_text = (
            "[PAYMENT] **ОПЛАТА ПІДПИСКИ**\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "📋 **Доступні тарифи:**\n\n"
            "🔥 **Преміум (1 місяць)** - 99₴\n"
            "   [OK] Доступ до закритої групи\n"
            "   [OK] Discord сервер\n"
            "   [OK] Підтримка 24/7\n\n"
            "💎 **VIP (3 місяці)** - 249₴\n"
            "   [OK] Все з Преміум\n"
            "   [OK] Бонуси та привілеї\n"
            "   [OK] Приоритетна підтримка\n\n"
            "[START] **Elite (6 місяців)** - 449₴\n"
            "   [OK] Все з VIP\n"
            "   [OK] Ексклюзивний контент\n"
            "   [OK] Персональний менеджер\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "📞 **Підтримка:** @YamatoSupport"
        )
        
        # Try to create payment keyboard from payment.json
        try:
            keyboard = await kf.keyb_pay()
            if keyboard:
                await message.answer(payment_text, reply_markup=keyboard, parse_mode="Markdown")
            else:
                # Fallback to simple text if keyboard creation fails
                await message.answer(payment_text, parse_mode="Markdown")
                await message.answer("Доступні тарифи:\n[PAYMENT] Карткою: /pay_card\n🪙 USDT: /pay_usdt")
        except Exception as keyboard_error:
            logger.error(f"Error creating payment keyboard: {keyboard_error}")
            # Use basic payment selection keyboard
            await message.answer(payment_text, reply_markup=kb.keyboard_payselect, parse_mode="Markdown")
        
    except Exception as e:
        logger.error(f"Error in payment handler for {message.from_user.id}: {e}")
        await message.answer("[ERROR] Сталася помилка. Спробуйте пізніше.")


@router.message(F.text == "⭐ Особистий кабінет")
async def personal_cabinet(message: Message, state: FSMContext):
    """Handle personal cabinet button"""
    logger.info(f"User {message.from_user.id} opened personal cabinet")
    
    try:
        # Get user subscription info using menu_subscribe
        data = await rq.menu_subscribe(message.from_user.id)
        
        if data and data.get("type") == True:
            # Active subscription
            cabinet_text = (
                "⭐ **ОСОБИСТИЙ КАБІНЕТ**\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"[USER] **Користувач:** {message.from_user.first_name}\n"
                f"🆔 **ID:** {message.from_user.id}\n"
                f"[OK] **Статус:** Активна підписка\n\n"
                "[TARGET] **Ваші можливості:**\n"
                "   [OK] Доступ до групи\n"
                "   [OK] Discord сервер\n"
                "   [OK] Підтримка 24/7\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
            )
            await message.answer(cabinet_text, parse_mode="Markdown")
            
            # Send links if available
            if data.get("text"):
                links_text = "🔗 **ПОСИЛАННЯ НА ДОСТУП:**\n\n"
                await message.answer(links_text, parse_mode="Markdown")
                for link in data["text"]:
                    if link:
                        await message.answer(link)
        else:
            # No active subscription
            cabinet_text = (
                "⭐ **ОСОБИСТИЙ КАБІНЕТ**\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"[USER] **Користувач:** {message.from_user.first_name}\n"
                f"🆔 **ID:** {message.from_user.id}\n"
                f"[ERROR] **Статус:** Немає активної підписки\n\n"
                "[INFO] **Оформити підписку:**\n"
                "   [PAYMENT] Натисніть кнопку \"Оплата\"\n\n"
                "[TARGET] **Переваги підписки:**\n"
                "   [OK] Доступ до закритої групи\n"
                "   [OK] Discord сервер\n"
                "   [OK] Підтримка 24/7\n"
                "   [OK] Ексклюзивний контент\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
            )
            await message.answer(cabinet_text, reply_markup=kb.keyboard_main, parse_mode="Markdown")
        
    except Exception as e:
        logger.error(f"Error in cabinet handler for {message.from_user.id}: {e}")
        await message.answer("[ERROR] Сталася помилка. Спробуйте пізніше.")


# ════════════════════════════════════════════════════════════════
# 🔘 CALLBACK HANDLERS  
# ════════════════════════════════════════════════════════════════

@router.callback_query(F.data.startswith("case_"))
async def handle_payment_plan(callback: CallbackQuery, state: FSMContext):
    """Handle payment plan selection"""
    logger.info(f"User {callback.from_user.id} selected payment plan: {callback.data}")
    
    try:
        # Extract plan type from callback data
        plan_type = int(callback.data.split("_")[1])
        
        # Get payment data
        payment_data = read_json_payment()
        if not payment_data:
            await callback.answer("[ERROR] Помилка завантаження тарифів")
            return
            
        # Find selected plan
        selected_plan = None
        for plan in payment_data:
            if plan.get("type") == plan_type:
                selected_plan = plan
                break
                
        if not selected_plan:
            await callback.answer("[ERROR] Тариф не знайдено")
            return
            
        # Show payment methods
        payment_method_text = (
            f"[PAYMENT] **{selected_plan['name']}**\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"[MONEY] **Вартість:** ${selected_plan['cost']}\n"
            f"[SCHEDULE] **Тривалість:** {selected_plan['days']} днів\n\n"
            "🔸 **Оберіть спосіб оплати:**\n"
            "   [PAYMENT] Картка\n"
            "   🪙 USDT криптовалюта\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        )
        
        # Store selected plan in state
        await state.update_data(selected_plan=selected_plan)
        
        await callback.message.edit_text(
            payment_method_text, 
            reply_markup=kb.keyboard_payselect,
            parse_mode="Markdown"
        )
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Error handling payment plan selection: {e}")
        await callback.answer("[ERROR] Помилка обробки тарифу")


@router.callback_query(F.data.startswith("paymethod_"))
async def handle_payment_method(callback: CallbackQuery, state: FSMContext):
    """Handle payment method selection"""
    method = callback.data.split("_")[1]  # cash or crypto
    logger.info(f"User {callback.from_user.id} selected payment method: {method}")
    
    try:
        state_data = await state.get_data()
        selected_plan = state_data.get("selected_plan")
        
        if not selected_plan:
            await callback.answer("[ERROR] Спочатку оберіть тариф")
            return
            
        if method == "cash":
            # Card payment
            payment_text = (
                f"[PAYMENT] **ОПЛАТА КАРТКОЮ**\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"📦 **Тариф:** {selected_plan['name']}\n"
                f"[MONEY] **До сплати:** ${selected_plan['cost']}\n\n"
                f"🔗 **Посилання для оплати:**\n"
                f"{selected_plan.get('url', 'Посилання недоступне')}\n\n"
                f"[WARNING] **Після оплати:**\n"
                f"1. Зробіть скріншот чеку\n"
                f"2. Надішліть його в підтримку @YamatoSupport\n"
                f"3. Доступ буде активовано протягом 24 годин\n\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
            )
            keyboard = kb.keyboard_gopay
            
        else:  # crypto
            # USDT payment
            payment_text = (
                f"🪙 **ОПЛАТА USDT**\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"📦 **Тариф:** {selected_plan['name']}\n"
                f"[MONEY] **До сплати:** ${selected_plan['cost']} USDT\n\n"
                f"📍 **Гаманець для переказу:**\n"
                f"`{WALLET}`\n\n"
                f"[WARNING] **ВАЖЛИВО:**\n"
                f"• Відправляйте точну суму\n"
                f"• Використовуйте мережу TRC20\n"
                f"• Зберігайте хеш транзакції\n\n"
                f"📞 **Підтримка:** @YamatoSupport\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
            )
            keyboard = kb.keyboard_gopayUSDT
            
        await callback.message.edit_text(
            payment_text,
            reply_markup=keyboard,
            parse_mode="Markdown"
        )
        await callback.answer()
        
    except Exception as e:
        logger.error(f"Error handling payment method: {e}")
        await callback.answer("[ERROR] Помилка обробки способу оплати")