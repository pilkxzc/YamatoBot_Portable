from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InputFile, FSInputFile
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import app.keyboards as kb
from app.keyboards import keyboard_main
import app.keyb_func as kf
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, ChatMemberUpdated
import re
import logging
import asyncio
import database.requests as rq
import json
import os
from datetime import datetime, timedelta
from app.util import read_json_payment
from app.payment import get_url
from dotenv import load_dotenv
from aiogram.types import BufferedInputFile
import random
from functools import wraps

load_dotenv()
router = Router()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = Router()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Timeout decorator to prevent handlers from hanging
def timeout_handler(timeout_seconds=30):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await asyncio.wait_for(func(*args, **kwargs), timeout=timeout_seconds)
            except asyncio.TimeoutError:
                logging.error(f"Handler {func.__name__} timed out after {timeout_seconds} seconds")
                # Try to send error message to user if possible
                if args and hasattr(args[0], 'answer'):
                    try:
                        await args[0].answer("⚠️ Операция заняла слишком много времени. Попробуйте позже.")
                    except:
                        pass
                raise
            except Exception as e:
                logging.error(f"Error in handler {func.__name__}: {e}")
                # Try to send error message to user if possible
                if args and hasattr(args[0], 'answer'):
                    try:
                        await args[0].answer("❌ Произошла ошибка. Попробуйте позже.")
                    except:
                        pass
                raise
        return wrapper
    return decorator

WALLET = os.getenv("WALLET")

def load_settings():
    with open("settings.json", "r", encoding="utf-8") as stream:
        settings_data = json.load(stream)
    return settings_data

info_payment = read_json_payment()
param = load_settings()
ADMIN_IDS = param["admin_id"]
GROUP_IDS = param["group_id"]

class ChatStates(StatesGroup):
    in_chat = State()
    input_promo = State()
    input_mail = State()
    admin_setid = State()
    admin_setusername = State()
    admin_setpromo = State()

# ═══════════════════════════════════════════════════════════════════════════
# [START] ОСНОВНЫЕ ХЕНДЛЕРЫ
# ═══════════════════════════════════════════════════════════════════════════

@router.message(CommandStart())
@timeout_handler(30)
async def cmd_start(message: Message, state: FSMContext):
    logger.info(f"User {message.from_user.id} started bot")
    
    # Відразу відправляємо привітання, не чекаючи БД
    welcome_text = (
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👋 **Вітаємо, {message.from_user.first_name}!**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "[TARGET] **Yamato Payment Bot**\n\n"
        "🔹 Оберіть дію з меню нижче:\n"
        "   [💳] **Оплата** - придбати підписку\n"
        "   ⭐ **Особистий кабінет** - інформація про підписку\n\n"
        "✨ **Після оплати ви отримаєте:**\n"
        "   [OK] Доступ до закритої Telegram групи\n"
        "   [OK] Доступ до Discord сервера\n"
        "   [OK] Підтримка 24/7\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    
    # Відправляємо відповідь негайно
    await message.answer(welcome_text, reply_markup=keyboard_main, parse_mode="Markdown")
    await state.set_state(ChatStates.in_chat)
    await state.update_data(history=[])
    
    # Реєструємо користувача асинхронно в фоні
    async def register_user():
        try:
            await rq.add_user_if_notexists(
                tg_id=message.from_user.id, 
                name=message.from_user.full_name, 
                price_plan=199,
                day_plan=30
            )
            logger.info(f"User {message.from_user.id} registered successfully")
        except Exception as e:
            logger.error(f"Background user registration error: {e}")
    
    # Запускаємо реєстрацію в фоні
    asyncio.create_task(register_user())
    
    logger.info(f"Successfully sent welcome message to {message.from_user.id}")

@router.message(F.text == "[💳] Оплата")
@timeout_handler(25)
async def main_pay(message: Message, state: FSMContext):
    logger.info(f"User {message.from_user.id} clicked payment button")
    
    # Відразу відправляємо текст про тарифи
    payment_text = (
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "[💳] **ТАРИФНІ ПЛАНИ**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "📌 Оберіть підходящий тариф нижче:\n\n"
        "[MONEY] Всі тарифи включають:\n"
        "   [OK] Доступ до Telegram групи\n"
        "   [OK] Доступ до Discord сервера\n"
        "   [OK] Підтримка 24/7\n"
    )
    
    await state.clear()
    
    # Відправляємо повідомлення з завантаженням
    loading_msg = await message.answer(
        payment_text + "\n⏳ Завантажую тарифи...", 
        parse_mode="Markdown"
    )
    
    # Асинхронно завантажуємо клавіатуру
    async def load_keyboard_async():
        try:
            keyboard = await kf.keyb_pay()
            await loading_msg.edit_text(
                payment_text, 
                reply_markup=keyboard,
                parse_mode="Markdown"
            )
            logger.info(f"Successfully sent payment options to {message.from_user.id}")
        except Exception as e:
            logger.error(f"Error loading payment keyboard: {e}")
            await loading_msg.edit_text(
                payment_text + "\n[ERROR] Помилка завантаження тарифів. Спробуйте ще раз.",
                parse_mode="Markdown"
            )
    
    # Запускаємо завантаження в фоні
    asyncio.create_task(load_keyboard_async())

@router.message(F.text == "💬 Підтримка")
@timeout_handler(10)
async def main_support(message: Message, state: FSMContext):
    await state.clear()
    support_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✍️ Написати менеджеру", url="https://t.me/OlezhaCrypto")]
    ])
    await message.answer(
        "💬 <b>ПІДТРИМКА</b>\n\n"
        "Виникли питання чи потрібна допомога?\n"
        "Наш менеджер завжди на зв'язку! 👇",
        reply_markup=support_keyboard,
        parse_mode="HTML"
    )

@router.message(F.text == "⭐ Особистий кабінет")
@timeout_handler(20)
async def main_subs(message: Message, state: FSMContext):
    logger.info(f"User {message.from_user.id} opened personal cabinet")
    
    await state.clear()
    
    # Відразу відправляємо заголовок кабінету
    cabinet_header = (
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"⭐ **ОСОБИСТИЙ КАБІНЕТ**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👤 **Користувач:** {message.from_user.full_name}\n"
        f"🆔 **ID:** `{message.from_user.id}`\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    await message.answer(cabinet_header, parse_mode="Markdown")
    
    # Показуємо індикатор завантаження
    loading_msg = await message.answer("🔄 Завантаження даних підписки...")
    
    # Асинхронно завантажуємо дані підписки
    async def load_subscription_data():
        try:
            data = await rq.menu_subscribe(message.from_user.id)
            if data:
                if data["type"] == False:
                    # Підписка не знайдена або закінчилась
                    await loading_msg.edit_text(data["text"], parse_mode="Markdown")
                elif data["type"] == True:
                    # Активна підписка
                    subscription_links = (
                        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                        "[OK] **АКТИВНА ПІДПИСКА**\n"
                        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                        "🎉 Ваша підписка активна!\n\n"
                        "🔗 **ПОСИЛАННЯ НА ДОСТУП:**\n"
                    )
                    await loading_msg.edit_text(subscription_links, parse_mode="Markdown")
                    
                    # Відправляємо посилання
                    for x in data["text"]:
                        if x:
                            await message.answer(x)
                    
                    # Асинхронно отримуємо інформацію про термін дії
                    async def get_expiry_info():
                        try:
                            d = await rq.user_get_exptime(tg_id=message.from_user.id)
                            if d:
                                diff = d - datetime.now()
                                hours = diff.seconds // 3600
                                
                                # Визначаємо статус за кількістю днів
                                if diff.days < 3:
                                    status_emoji = "[WARNING]"
                                    status_text = "Завершується незабаром!"
                                elif diff.days < 7:
                                    status_emoji = "⏰"
                                    status_text = "Менше тижня"
                                else:
                                    status_emoji = "[OK]"
                                    status_text = "Активна"
                                
                                # Форматуємо дату вручну
                                date_str = f"{d.day:02d}.{d.month:02d}.{d.year} {d.hour:02d}:{d.minute:02d}"
                                
                                subscription_info = (
                                    "\n[STATS] **ІНФОРМАЦІЯ ПРО ПІДПИСКУ:**\n"
                                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                                    f"{status_emoji} **Статус:** {status_text}\n\n"
                                    f"⏰ **Залишилось:** {diff.days} днів {hours} годин\n"
                                    f"⏰ **Закінчується:** {date_str}\n"
                                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                                )
                                
                                if diff.days < 7:
                                    subscription_info += (
                                        "[INFO] **Рекомендація:**\n"
                                        "   Продовжте підписку заздалегідь,\n"
                                        "   щоб не втратити доступ!\n\n"
                                        "   👉 Натисніть '[💳] Оплата'"
                                    )
                                else:
                                    subscription_info += (
                                        "[INFO] **Все чудово!**\n"
                                        "   Насолоджуйтесь доступом до\n"
                                        "   нашої спільноти!"
                                    )
                                
                                await message.answer(subscription_info, parse_mode="Markdown")
                        except Exception as e:
                            logger.error(f"Error getting expiry info: {e}")
                    
                    # Запускаємо отримання інформації про термін в фоні
                    asyncio.create_task(get_expiry_info())
            else:
                error_text = (
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "[ERROR] **ПОМИЛКА**\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                    "[WARNING] Не вдалося завантажити дані\n\n"
                    "📞 Зв'яжіться з підтримкою:\n"
                    "   @OlezhaCrypto\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
                )
                await loading_msg.edit_text(error_text, parse_mode="Markdown")
                
            logger.info(f"Successfully completed cabinet for {message.from_user.id}")
            
        except Exception as e:
            logger.error(f"Error in cabinet data loading: {e}")
            error_text = (
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "[ERROR] **ПОМИЛКА ЗАВАНТАЖЕННЯ**\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                "[WARNING] Не вдалося завантажити дані кабінету\n"
                "Спробуйте ще раз пізніше\n\n"
                "📞 **Підтримка:** @OlezhaCrypto\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
            )
            await loading_msg.edit_text(error_text, parse_mode="Markdown")
    
    # Запускаємо завантаження даних в фоні
    asyncio.create_task(load_subscription_data())

# ═══════════════════════════════════════════════════════════════════════════
# [PAYMENT] PAYMENT HANDLERS
# ═══════════════════════════════════════════════════════════════════════════

def get_item(type1: int) -> dict:
    for x in info_payment:
        if x["type"] == type1:
            return x

@router.callback_query(F.data.startswith("case_"))
@timeout_handler(35)
async def category(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    itype = int(callback.data.split("_")[-1])
    await state.update_data(itype=itype)
    x = get_item(itype)
    full_name = callback.from_user.full_name
    logger.info(f"User selected plan: {x['cost']}, days: {x['days']}")
    
    # Відразу відправляємо інформацію про тариф
    m = int(x['days']/30)
    
    tariff_text = (
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "[MONEY] **ТАРИФ ОБРАНО**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
    )
    
    if m <= 1:
        tariff_text += f"⏰ **Термін:** {m} місяць\n"
    else:
        tariff_text += f"⏰ **Термін:** {m} місяці\n"
        
    tariff_text += (
        f"💵 **Вартість:** ${x['cost']}\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    
    await callback.message.answer(tariff_text, parse_mode="Markdown")
    
    # Асинхронно обробляємо БД операції
    async def process_user_data():
        try:
            await rq.add_user_if_notexists(
                tg_id=callback.from_user.id, 
                name=full_name,
                price_plan=x['cost'],
                day_plan=x['days']
            )
        except Exception as e:
            logger.error(f"Database error in category: {e}")
    
    # Запускаємо обробку БД в фоні
    asyncio.create_task(process_user_data())
    
    # Відразу просимо email
    email_request = (
        "\n📧 **ВВЕДІТЬ EMAIL**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "✉️ Вкажіть вашу електронну пошту для:\n"
        "   • Підтвердження оплати\n"
        "   • Отримання чеків\n"
        "   • Важливих повідомлень\n\n"
        "[INFO] Приклад: example@gmail.com"
    )
    await callback.message.answer(email_request, parse_mode="Markdown")
    await state.set_state(ChatStates.input_mail)

def is_valid_email(email):
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    return re.match(pattern, email) is not None

@router.message(ChatStates.input_mail)
@timeout_handler(15)
async def get_mail(message: Message, state: FSMContext):
    valid_email = is_valid_email(message.text)
    if not valid_email:
        error_text = (
            "[WARNING] **НЕВІРНИЙ EMAIL**\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "[ERROR] Це не схоже на email адресу\n\n"
            "[INFO] **Правильний формат:**\n"
            "   example@gmail.com\n"
            "   user123@mail.com\n\n"
            "✍️ Спробуйте ще раз:"
        )
        await message.answer(error_text, parse_mode="Markdown")
        return
    
    # Відразу підтверджуємо email
    email_confirmed = (
        "[OK] **EMAIL ПІДТВЕРДЖЕНО**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📧 **Ваш email:** {message.text}\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    await message.answer(email_confirmed, parse_mode="Markdown")
    
    # Асинхронно зберігаємо email
    async def save_email():
        try:
            await rq.add_mail(tg_id=int(message.from_user.id), mail=message.text)
        except Exception as e:
            logger.error(f"Background email save error: {e}")
    
    # Запускаємо збереження в фоні
    asyncio.create_task(save_email())
    
    # Відразу просимо промокод
    promo_request = (
        "\n🎁 **ПРОМОКОД**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "💸 Введіть промокод, якщо є\n"
        "   (або напишіть 'немає')\n\n"
        "[TARGET] **Промокод дає:**\n"
        "   • Знижку на тариф\n"
        "   • Додаткові бонуси\n"
        "   • Приємні сюрпризи"
    )
    await message.answer(promo_request, parse_mode="Markdown")
    await state.set_state(ChatStates.input_promo)

@router.message(ChatStates.input_promo)
@timeout_handler(20)
async def handle_promo(message: Message, state: FSMContext):
    data = await state.get_data()
    itype = data.get("itype", 0)
    await state.clear()
    await state.update_data(itype=itype)
    
    # Відразу підтверджуємо промокод
    promo_saved = (
        "[OK] **ПРОМОКОД ЗБЕРЕЖЕНО**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🎁 **Код:** {message.text.upper()}\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    await message.answer(promo_saved, parse_mode="Markdown")
    
    # Асинхронно зберігаємо промокод
    async def save_promo():
        try:
            await rq.add_promo(tg_id=message.from_user.id, promo=message.text.upper())
        except Exception as e:
            logger.error(f"Background promo save error: {e}")
    
    # Запускаємо збереження в фоні
    asyncio.create_task(save_promo())
    
    # Відразу показуємо способи оплати
    payment_method = (
        "\n[💳] **ОБЕРІТЬ СПОСІБ ОПЛАТИ**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🔹 **Доступні методи:**\n"
        "   💵 Криптовалюта (USDT TRC20)\n"
        "   [💳] Банківська карта\n\n"
        "👇 Оберіть зручний варіант:"
    )
    await message.answer(payment_method, parse_mode='Markdown', reply_markup=kb.keyboard_payselect)

@router.callback_query(F.data == "paymethod_crypto")
@timeout_handler(40)
async def pay_crypto(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    data = await state.get_data()
    itype = data.get("itype", 0)
    x = get_item(itype)
    
    logger.info(f"Crypto payment selected - itype: {itype}, tariff: {x}")
    
    value = cost_tail(x["cost"])
    
    crypto_payment_text = (
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "[MONEY] **ОПЛАТА КРИПТОВАЛЮТОЮ**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🪙 **Мережа:** TRC20 (TRON)\n"
        "💵 **Валюта:** USDT\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "📍 **АДРЕСА ГАМАНЦЯ:**\n"
        f"```\n{WALLET}\n```\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"💸 **СУМА ДО ОПЛАТИ:** `{value[0]}` USDT\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "[WARNING] **ВАЖЛИВО!**\n\n"
        "‼️ Обов'язково переведіть **ТОЧНУ** суму\n"
        f"   **{value[0]} USDT**\n\n"
        "🔸 Копійки (`.{value[1]}`) - це ваш\n"
        "   унікальний ідентифікатор!\n\n"
        "🔸 Без точної суми оплата\n"
        "   **НЕ БУДЕ** зарахована!\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "📞 **Підтримка:** @OlezhaCrypto\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    
    await state.update_data(amount=value)
    await callback.message.answer(crypto_payment_text, reply_markup=kb.keyboard_gopayUSDT, parse_mode="Markdown")

@router.callback_query(F.data == "paymethod_cash")
@timeout_handler(30)
async def pay_cash(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    data = await state.get_data()
    itype = data.get("itype", 0)
    x = get_item(itype)
    
    # Відразу показуємо повідомлення про генерацію
    processing_text = (
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "[SYNC] **ГЕНЕРАЦІЯ ПОСИЛАННЯ**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "⏳ Створюємо посилання для оплати...\n"
        "   Зачекайте кілька секунд\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    loading_msg = await callback.message.answer(processing_text, parse_mode="Markdown")
    
    # Асинхронно обробляємо оплату в фоні
    async def process_payment():
        try:
            id = callback.from_user.id
            price = await rq.go_pay(id)
            payment_ = get_url(id_tg=id, itype=itype, price=x["cost"])
            payment_url = payment_["url"]
            payment_id = payment_["id"]

            payment_card_text = (
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "[💳] **ОПЛАТА КАРТКОЮ**\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"💵 **Сума до оплати:** ${price}\n\n"
                "🔹 Натисніть кнопку нижче\n"
                "🔹 Введіть дані картки\n"
                "🔹 Підтвердіть оплату\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "🔒 **Безпечна оплата**\n"
                "   Всі дані захищені SSL\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
            )
            
            logger.info(f"Card payment generated - amount: ${price}, url: {payment_url[:20]}...")
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="💳 Оплатити картою", url=payment_url)]
            ])

            await loading_msg.edit_text(payment_card_text, reply_markup=keyboard, parse_mode='Markdown')
        except Exception as e:
            error_text = (
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "[ERROR] **ПОМИЛКА**\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                "[WARNING] Не вдалося створити посилання\n\n"
                "📞 Зв'яжіться з підтримкою:\n"
                "   @OlezhaCrypto\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
            )
            await loading_msg.edit_text(error_text, parse_mode="Markdown")
            logger.error(f"paymethod_cash error: {e}")
    
    # Запускаємо обробку оплати в фоні
    asyncio.create_task(process_payment())

# Helper functions
from collections import deque
generated_tails = deque(maxlen=20)

def generate_unique_tail():
    past_tail = set(generated_tails)
    while True:
        tail = random.randint(1, 999)
        if tail not in past_tail:
            x_tail = f"{tail:03d}"
            generated_tails.append(x_tail)
            return x_tail

def cost_tail(cost: int) -> tuple:
    tail_str = generate_unique_tail()
    new_value = cost + int(tail_str) / 1000
    return new_value, tail_str