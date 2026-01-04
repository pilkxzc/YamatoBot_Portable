from aiogram import Router,F, Bot
from aiogram.types import Message, CallbackQuery, InputFile, FSInputFile
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import app.keyboards as kb
from app.keyboards import keyboard_main
import app.keyb_func  as kf
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, ChatMemberUpdated
import re
from app.generators import create_response
import logging
import database.requests as rq
import json
from datetime import datetime, timedelta
from app.util import read_json_payment
from app.payment import get_url
from dotenv import load_dotenv
import asyncio
import os
#from io import BytesIO
from aiogram.types import BufferedInputFile
import random
from app.util import append_to_regulated_file
from collections import deque
generated_tails = deque(maxlen = 20)  #set()

load_dotenv()
router = Router()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)





WALLET=os.getenv("WALLET")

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

# Простий тестовий хендлер для /start
@router.message(Command("start"))
async def simple_start(message: Message, state: FSMContext):
    logger.error(f"ПРОСТИЙ СТАРТ: {message.from_user.id}")
    try:
        await message.answer("[START] Привіт! Це тестове повідомлення від бота.", reply_markup=keyboard_main)
        logger.error(f"ПОВІДОМЛЕННЯ ВІДПРАВЛЕНО")
    except Exception as e:
        logger.error(f"ПОМИЛКА ВІДПРАВКИ: {e}")

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    logger.info(f"[START] User {message.from_user.id} ({message.from_user.full_name}) started bot")
    
    try:
        # Спочатку реєструємо користувача
        logger.info(f"[START] Registering user {message.from_user.id}")
        await rq.add_user_if_notexists(tg_id=message.from_user.id, 
                          user_name=message.from_user.full_name, 
                          price_plan=199,
                          day_plan=30)
        logger.info(f"[START] User {message.from_user.id} registered successfully")
        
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
        
        logger.info(f"[START] Sending welcome message to {message.from_user.id}")
        await message.answer(welcome_text, reply_markup=kb.keyboard_main, parse_mode="Markdown")
        logger.info(f"[START] Welcome message sent to {message.from_user.id}")
        
        await state.set_state(ChatStates.in_chat)
        await state.update_data(history=[])
        
        logger.info(f"[START] Successfully completed /start for {message.from_user.id}")
        
    except Exception as e:
        logger.error(f"[START] Error for user {message.from_user.id}: {e}", exc_info=True)
        try:
            await message.answer("Вибачте, сталась помилка. Спробуйте ще раз.")
        except Exception as e2:
            logger.error(f"[START] Failed to send error message: {e2}")

# Простий хендлер для кнопки оплати
@router.message(F.text == "[PAYMENT] Оплата")
async def simple_payment(message: Message):
    logger.error(f"КНОПКА ОПЛАТИ: {message.from_user.id}")
    await message.answer("[PAYMENT] Ви натиснули кнопку оплати!")

# Простий хендлер для особистого кабінету
@router.message(F.text == "⭐ Особистий кабінет")
async def simple_cabinet(message: Message):
    logger.error(f"КНОПКА КАБІНЕТУ: {message.from_user.id}")
    await message.answer("⭐ Ви відкрили особистий кабінет!")

@router.message(F.text=="[PAYMENT] Оплата")
async def main_pay(message:Message, state:FSMContext):
    logger.info(f"[PAYMENT] User {message.from_user.id} clicked payment button")
    
    try:
        await state.clear()
        payment_text = (
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "[PAYMENT] **ТАРИФНІ ПЛАНИ**\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "📌 Оберіть підходящий тариф нижче:\n\n"
            "[MONEY] Всі тарифи включають:\n"
            "   [OK] Доступ до Telegram групи\n"
            "   [OK] Доступ до Discord сервера\n"
            "   [OK] Підтримка 24/7\n"
        )
        
        logger.info(f"[PAYMENT] Getting keyboard for user {message.from_user.id}")
        keyboard = await kf.keyb_pay()
        logger.info(f"[PAYMENT] Sending payment message to {message.from_user.id}")
        await message.answer(payment_text, 
                             reply_markup=keyboard,
                             parse_mode="Markdown")
        
        logger.info(f"[PAYMENT] Successfully sent payment options to {message.from_user.id}")
        
    except Exception as e:
        logger.error(f"[PAYMENT] Error for user {message.from_user.id}: {e}", exc_info=True)
        try:
            await message.answer("Вибачте, сталась помилка при завантаженні тарифів. Спробуйте ще раз.")
        except Exception as e2:
            logger.error(f"[PAYMENT] Failed to send error message: {e2}")

@router.message(F.text=="⭐ Особистий кабінет")
async def main_subs(message:Message, state:FSMContext):
    logger.info(f"[CABINET] User {message.from_user.id} opened personal cabinet")
    
    try:
        await state.clear()
        cabinet_header = (
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"⭐ **ОСОБИСТИЙ КАБІНЕТ**\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"[USER] **Користувач:** {message.from_user.full_name}\n"
            f"🆔 **ID:** `{message.from_user.id}`\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        )
        logger.info(f"[CABINET] Sending cabinet header to {message.from_user.id}")
        await message.answer(cabinet_header, parse_mode="Markdown")
        
        logger.info(f"[CABINET] Getting subscription data for {message.from_user.id}")
        data = await rq.menu_subscribe(message.from_user.id)
        logger.info(f"[CABINET] Data for {message.from_user.id}: {data}")
        
        if data:
            if data["type"]==False:
                # Підписка не знайдена або закінчилась
                await message.answer(data["text"], parse_mode="Markdown")
            elif data["type"]==True:
                # Активна підписка
                subscription_links = (
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "[OK] **АКТИВНА ПІДПИСКА**\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                    "🎉 Ваша підписка активна!\n\n"
                    "🔗 **ПОСИЛАННЯ НА ДОСТУП:**\n"
                )
                await message.answer(subscription_links, parse_mode="Markdown")
                
                # Відправляємо посилання
                for x in data["text"]:
                    if x:  # Перевірка чи посилання не пусте
                        await message.answer(x)
                
                # Інформація про термін дії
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
                    
                    # Форматуємо дату вручну (без strftime для уникнення помилок кодування)
                    date_str = f"{d.day:02d}.{d.month:02d}.{d.year} {d.hour:02d}:{d.minute:02d}"
                    
                    subscription_info = (
                        "\n[STATS] **ІНФОРМАЦІЯ ПРО ПІДПИСКУ:**\n"
                        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                        f"{status_emoji} **Статус:** {status_text}\n\n"
                        f"[SCHEDULE] **Залишилось:** {diff.days} днів {hours} годин\n"
                        f"⏰ **Закінчується:** {date_str}\n"
                        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                    )
                    
                    if diff.days < 7:
                        subscription_info += (
                            "[INFO] **Рекомендація:**\n"
                            "   Продовжте підписку заздалегідь,\n"
                            "   щоб не втратити доступ!\n\n"
                            "   👉 Натисніть '[PAYMENT] Оплата'"
                        )
                    else:
                        subscription_info += (
                            "[INFO] **Все чудово!**\n"
                            "   Насолоджуйтесь доступом до\n"
                            "   нашої спільноти!"
                        )
                    
                    await message.answer(subscription_info, parse_mode="Markdown")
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
            await message.answer(error_text, parse_mode="Markdown")
            
        logger.info(f"[CABINET] Successfully completed cabinet for {message.from_user.id}")
        
    except Exception as e:
        logger.error(f"[CABINET] Error for user {message.from_user.id}: {e}", exc_info=True)
        try:
            await message.answer("Вибачте, сталась помилка при завантаженні кабінету.")
        except Exception as e2:
            logger.error(f"[CABINET] Failed to send error message: {e2}")


# ════════════════════════════════════════════════════════════════
# 💬 AI CHAT (DISABLED)
# ════════════════════════════════════════════════════════════════
# AI функція тимчасово вимкнена - користувачі не повинні про неї знати

# @router.message(F.text == "💬 Чат")
# async def handle_chatAI(message: Message, state: FSMContext):
#     await state.set_state(ChatStates.in_chat)
#     await state.update_data(history=[])
#     chat_welcome = (
#         "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
#         "💬 **AI ЧАТ АКТИВОВАНО**\n"
#         "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
#         "🤖 Я готовий допомогти!\n\n"
#         "[INFO] **Можете запитати:**\n"
#         "   • Інформацію про тарифи\n"
#         "   • Технічну підтримку\n"
#         "   • Загальні питання\n\n"
#         "✍️ Напишіть ваше питання:"
#     )
#     await message.answer(chat_welcome, parse_mode="Markdown")

# ════════════════════════════════════════════════════════════════

@router.message(Command("admin"))
async def admin_panel(message: Message):
    if message.from_user.id in ADMIN_IDS:
        admin_text = (
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "[SECURITY] **АДМІН ПАНЕЛЬ**\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "⚙️ Оберіть дію:"
        )
        await message.answer(admin_text, reply_markup=kb.keyboard_admin, parse_mode="Markdown")
    else:
        await message.answer(
            "⛔ **Доступ заборонено**\n\n"
            "У вас немає прав для використання адмін панелі.",
            parse_mode="Markdown"
        )

@router.message(Command("testpay"))
async def test_payment_command(message: Message):
    """Тестова команда для симуляції платежу"""
    if message.from_user.id in ADMIN_IDS:
        try:
            # Імпортуємо Redis клієнт
            from app.redis_client import create_redis_client
            import json
            
            # Створюємо тестовий платіж
            test_payment = {
                "user_id": message.from_user.id,
                "amount": 199.555,
                "code": "555",
                "timestamp": datetime.now().isoformat(),
                "status": "confirmed"
            }
            
            # Відправляємо у Redis
            redis_client = await create_redis_client()
            result = await redis_client.publish('usdt_payments', json.dumps(test_payment))
            await redis_client.close()
            
            await message.answer(
                f"[OK] **Тест платіж відправлено**\n\n"
                f"[USER] **Користувач:** {message.from_user.id}\n"
                f"[MONEY] **Сума:** 199.555 USDT\n"
                f"[STATS] **Підписників:** {result}\n"
                f"⏰ **Час:** {datetime.now().strftime('%H:%M:%S')}\n\n"
                f"[SYNC] Очікуйте обробки...",
                parse_mode="Markdown"
            )
            
        except Exception as e:
            await message.answer(f"[ERROR] Помилка тесту: {e}")
            logger.error(f"Test payment error: {e}")
    else:
        await message.answer("⛔ Тільки для адмінів")


@router.message(StateFilter('gen_answer'))
async def msg_busy(message:Message):
    await message.reply("wait....")

def manage_history(history, user, assistant):
    history.append({"role": "user", "content": user})
    history.append({"role": "assistant", "content": assistant})
    return history

@router.message(ChatStates.in_chat)
async def generate_message(message:Message, state: FSMContext):
    await message.bot.send_chat_action(
        chat_id=message.chat.id,
        action="typing"
    )
    await state.set_state("gen_answer")

    data = await state.get_data()
    history = data.get("history", [])
    # print(history)
    try:
        result = None
        result = await create_response(message.text,
                        history=history)
        updated_history = manage_history(history=history, user=message.text, assistant=result)
        await state.update_data(history=updated_history)
    except Exception as e:
        await message.answer("Вибачте, сталась помилка")    
        logging.error(f"generate answer llm = {e}")
    finally:
        await state.set_state(ChatStates.in_chat)
    if result is None:
        result = "chatAI"

    await message.answer(result,  parse_mode='Markdown')
    try:
        text1 = "_____________________________________ \n"
        text1 += "User:\t" + message.text + "\n"
        text1 += "AI:\t" + result 
        append_to_regulated_file(text1)

    except Exception as e:
        logger.error(f"write text answer to file - {e}")
    logging.info(f"Chat message from {message.from_user.id}. History: {len(updated_history)//2} pairs")
    #logging.info(updated_history)

# Обробник для користувачів без активного стану
@router.message()
async def handle_any_message(message: Message, state: FSMContext):
    """Обробляє всі інші повідомлення від користувачів без стану"""
    logger.info(f"[HANDLER] Any message from {message.from_user.id}: '{message.text}' (type: {type(message.text)})")
    
    try:
        current_state = await state.get_state()
        logger.info(f"[HANDLER] Current state for {message.from_user.id}: {current_state}")
        
        if current_state is None:
            # Якщо немає активного стану, перенаправляємо на головне меню
            logger.info(f"[HANDLER] No state - sending welcome menu to {message.from_user.id}")
            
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
            await state.update_data(history=[])
            
            # Реєструємо користувача
            await rq.add_user_if_notexists(tg_id=message.from_user.id, 
                              user_name=message.from_user.full_name, 
                              price_plan=199,
                              day_plan=30)
            
            logger.info(f"[HANDLER] Successfully sent welcome to {message.from_user.id}")
            
        else:
            # Якщо є стан, але повідомлення не оброблено, показуємо довідку
            logger.info(f"[HANDLER] User {message.from_user.id} has state but message not handled - showing help")
            
            help_text = (
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "❓ **ДОВІДКА**\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                "🔹 Використовуйте кнопки меню:\n"
                "   [PAYMENT] **Оплата** - для покупки підписки\n"
                "   ⭐ **Особистий кабінет** - для перевірки статусу\n\n"
                "📞 **Потрібна допомога?**\n"
                "   Напишіть @OlezhaCrypto\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
            )
            await message.answer(help_text, reply_markup=kb.keyboard_main, parse_mode="Markdown")
            
    except Exception as e:
        logger.error(f"[HANDLER] Error handling message from {message.from_user.id}: {e}", exc_info=True)
        try:
            await message.answer("Вибачте, сталась помилка. Спробуйте команду /start")
        except:
            pass



@router.callback_query(F.data == "llm_exit")
async def exit_chat(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("[OK] Ви вийшли з чату")
    await callback.message.answer(
        "Виберіть дію:",
        reply_markup=kb.keyboard_main
    )
    await callback.answer()

@router.callback_query(F.data == "llm_clear")
async def exit_chat(callback: CallbackQuery, state: FSMContext):
    await state.update_data(history=[])
    await callback.message.answer("[OK] чисто")

@router.callback_query(F.data == "admin_addtg")
async def admin_addtg(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("admin_addtg")
    id = 434929647
    expire_date = datetime.now() + timedelta(days=10)
    try:
        intvite_link = await callback.message.bot.create_chat_invite_link(
                chat_id = GROUP_IDS[0],
                name = f"link for = {id}",
                expire_date=expire_date,
                member_limit = 1
                )
        await callback.message.answer(f"you link = {intvite_link.invite_link}")
        await callback.bot.send_message(chat_id=id, text = intvite_link.invite_link)
    except Exception as e:
        print(f"problem messga = {e}")

@router.callback_query(F.data == "admin_getall")
async def admin_getall(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("admin_addtg")
    st = await rq.get_users()
    names = [user.user_name for user in st]
    text_to_send = "\n".join(names)
    await callback.message.answer(text_to_send)

def get_item(type1: int) -> dict:
    for x in info_payment:
        if x["type"] == type1:
            return x

###################################################################
############################################## ADMIN
###################################################################

@router.callback_query(F.data == "admin_countcusers")
async def admin_countcusers(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if callback.from_user.id in ADMIN_IDS:
        await callback.message.answer("[OK]  Count Users:")
        count = await rq.get_userspayed_count()
        text = f" кількість проплачених користувачів = {count} [USER]"
        await callback.message.answer(text)
    else:
        logger.info(f"hacker = {callback.from_user.id}")
 
@router.callback_query(F.data == "admin_countulastweek")
async def admin_countulastweek(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("[OK]  Count Users last week:")
    count = await rq.get_userspayed_countweek()
    text = f" кількість проплачених користувачів = {count} [USER]"
    await callback.message.answer(text)

@router.callback_query(F.data == "admin_countutoday")
async def admin_countutoday(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("[OK]  Count Users ToDay:")
    count = await rq.get_userspayed_today()
    text = f" кількість проплачених користувачів = {count} [USER]"
    await callback.message.answer(text)

@router.callback_query(F.data == "admin_searchid")
async def admin_searchid(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if callback.from_user.id in ADMIN_IDS:
        await callback.message.answer("введіть id")
        await state.set_state(ChatStates.admin_setid)

@router.message(ChatStates.admin_setid)
async def def_admin_setid(message:Message, state: FSMContext):
    await state.clear()
    if message.from_user.id in ADMIN_IDS:
        await show_info(message)
        # user_id = message.text
        # result = await rq.get_item_from_id(int(message.text))
        # if result:
        #     start_time = result["date_start"]
        #     exp_time = result["date_end"]
        #     text = f"[USER] User ID: '{user_id}', 🟢 Active\n"
        #     text += f"[OK]  Реєстрація: {start_time.strftime('%d.%m.%Y %H:%M')}\n"
        #     text += f"⏰  Завершення: {exp_time.strftime('%d.%m.%Y %H:%M')}\n"
        #     text += f"Influencer: {result['promo']}"
        # else:
        #     text = "empty"
        # await message.answer(text)

async def show_info(message: Message, id = None):
    try:
        if id:
            user_id = int(id)
        else:
            user_id = int(message.text)
        result = await rq.get_item_from_id(user_id)
    except Exception as e:
        logger.error(f"show_info - {e}")

    if result:
        start_time = result["date_start"]
        exp_time = result["date_end"]
        text = f"[USER] User ID: '{user_id}', 🟢 Active\n"
        text += f"[OK]  Реєстрація: {start_time.strftime('%d.%m.%Y %H:%M')}\n"
        text += f"⏰  Завершення: {exp_time.strftime('%d.%m.%Y %H:%M')}\n"
        text += f"Influencer: {result['promo']}"
    else:
        text = "empty"
    await message.answer(text)


@router.callback_query(F.data == "admin_searchname")
async def admin_searchusername(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if callback.from_user.id in ADMIN_IDS:
        await callback.message.answer("введіть fullname")
        await state.set_state(ChatStates.admin_setusername)

@router.message(ChatStates.admin_setusername)
async def def_admin_setusername(message:Message, state: FSMContext):
    await state.clear()
    if message.from_user.id in ADMIN_IDS:
        user_id = message.text
        result = await rq.get_id_from_username(message.text)
        if result:
            await show_info(message, result)

@router.callback_query(F.data == "admin_getxls")
async def admin_getxls(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if callback.from_user.id in ADMIN_IDS:
        xlsx_bytes = await rq.getxls_payed()

        #with open('userpayed_report.xlsx', 'wb') as f:
        #    f.write(xlsx_bytes)
        try:
            file = BufferedInputFile(xlsx_bytes, filename="userpayed_report.xlsx")
            chat_id = callback.from_user.id
            await callback.bot.send_document(chat_id=chat_id, document=file, caption="report")
        except Exception as e:
            logger.error(f"admin_getxls send document - e")

@router.callback_query(F.data == "admin_getxlstoday")
async def admin_getxlstoday(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if callback.from_user.id in ADMIN_IDS:
        xlsx_bytes = await rq.getxls_payed_today()
        try:
            file = BufferedInputFile(xlsx_bytes, filename="report_today.xlsx")
            chat_id = callback.from_user.id
            await callback.bot.send_document(chat_id=chat_id, document=file, caption="report_today")
        except Exception as e:
            logger.error(f"admin_getxls today send document - e")


@router.callback_query(F.data == "admin_getdb")
async def admin_getdb(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if callback.from_user.id in ADMIN_IDS:
        try:
            file_path = 'db.sqlite3'
            chat_id = callback.from_user.id
            file = FSInputFile(file_path, filename="backup.db")
            await callback.bot.send_document(chat_id=chat_id, document=file)
        except Exception as e:
            logger.error(f"admin_getdb - {e}")

@router.callback_query(F.data == "admin_showinfluencer")
async def admin_showinfluencer(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if callback.from_user.id in ADMIN_IDS:
        try:
            result = await rq.get_promo_counts()
            text1 = "Influencer:\n"
            if result:
                for x in result:
                    #text1 += f"• {x[0]:10}  =  {x[1]:5} [USER] \n"
                    promo = x[0]
                    count = x[1]
                    text1 += f"• {promo.ljust(12)} = {str(count).rjust(5)} [USER]\n"
                await callback.message.answer(text1)
        except Exception as e:
            logger.error(f"admin_showinfluencer - {e}")

@router.callback_query(F.data == "admin_regtoday")
async def admin_redtoday(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if callback.from_user.id in ADMIN_IDS:
        try:
            result = await rq.get_reg_today()
            if result:
                await callback.message.answer(f"[OK]  зареєструвались в боті за сьогодні = {result} [USER]\n")
                print(f" ***** reg = {result}")
        except Exception as e:
            logger.error(f"admin_regtoday - {e}")

@router.callback_query(F.data == "admin_regalltime")
async def admin_regalltime(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if callback.from_user.id in ADMIN_IDS:
        try:
            result = await rq.get_reg_alltime()
            if result:
                await callback.message.answer(f"[OK]  зареєструвались в боті(весь час) = {result} [USER]\n")
        except Exception as e:
            logger.error(f"admin_reg all time - {e}")

@router.callback_query(F.data == "admin_addinfluencer")
async def admin_addinfluencer(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if callback.from_user.id in ADMIN_IDS:
        await callback.message.answer("[OK] Введіть інфлюєнсера контакти тг в форматі: \ninfluencer_code:tg_code")
        await callback.message.answer("Приклад \nyamato:434929647")
        await state.set_state(ChatStates.admin_setpromo)

@router.message(ChatStates.admin_setpromo)
async def def_admin_setid(message:Message, state: FSMContext):
    await state.clear()
    if message.from_user.id in ADMIN_IDS:
        promo_code, tg_id =  message.text.split(":")
        print(f"____ {promo_code}  - {tg_id}")
        result = await rq.insert_influencer(
                tg_id = int(tg_id),
                promo_code =promo_code.upper()
                )
        if result:
            await message.answer("[OK] Done")
        else:
            await message.answer("[ERROR] Error")

@router.callback_query(F.data == "admin_reginfluencer")
async def admin_reginfluencer(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    result = await rq.get_all_influencers()
    text1 = "[OK] ID : Promo \n"
    if result:
        for x in result:
            text1 += f"[USER]{x.tg_id}\t:\t{x.promo_code}\n"
        await callback.message.answer(text1)
#######################################################
################# INFLUENCER PANEL

@router.message(Command("ipanel"))
async def admin_panel(message: Message):
    result = await rq.get_all_influencers()
    if result:
        admin_list = [x.tg_id for x in result]
        print(admin_list)
        if message.from_user.id in admin_list:
            print("____")
            await message.answer("[USER] Вітаю Вас, виберіть дію", reply_markup=kb.keyboard_ipanel)
 
@router.callback_query(F.data == "ipanel_countcusers")
async def ipanel_countcusers(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    result = await rq.get_promo_code_by_tg_id(int(callback.from_user.id))
    if result:
        count = await rq.count_users_by_promo(result)
        if count:
            text1 = f"[OK]  {count} користувачів"
        else:
            text1 = f"поки пусто :)"
        await callback.message.answer(text1)

@router.callback_query(F.data == "ipanel_getxls")
async def ipanel_getxls(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    promo = await rq.get_promo_code_by_tg_id(int(callback.from_user.id))
    if promo:
        try:
            bindata = await rq.get_users_report_influencer(promo)
            file = BufferedInputFile(bindata, filename="users_reportinf.xlsx")
            chat_id = callback.from_user.id
            await callback.bot.send_document(chat_id=chat_id, document=file, caption="report")
        except Exception as e:
            logger.error(f"ipanel_getxls  - {e}")

    
       
        
#########################################################
##################################################################################################
@router.callback_query(F.data.startswith("case_"))
async def category(callback:CallbackQuery, state: FSMContext):
    await callback.answer()
    itype = int(callback.data.split("_")[-1])
    await state.update_data(itype=itype)
    x = get_item(itype)
    full_name = callback.from_user.full_name
    logger.info(f"full name = {full_name}, price = {x['cost']}, day_plan = {x['days']}")
    try:
        m = int(x['days']/30)
        
        tariff_text = (
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "[MONEY] **ТАРИФ ОБРАНО**\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        )
        
        if m <= 1:
            tariff_text += f"[SCHEDULE] **Термін:** {m} місяць\n"
        else:
            tariff_text += f"� **Термін:** {m} місяці\n"
            
        tariff_text += (
            f"💵 **Вартість:** ${x['cost']}\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        )
        
        await callback.message.answer(tariff_text, parse_mode="Markdown")
        
        await rq.add_user_if_notexists(
                tg_id=callback.from_user.id, 
                name=full_name,
                price_plan=x['cost'],
                day_plan=x['days']
                )
        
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
    except Exception as e:
        logging.error(f"Select User Plan - {e}")

def is_valid_email(email):
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    return re.match(pattern, email) is not None


@router.message(ChatStates.input_mail)
async def enter_mail(message:Message, state: FSMContext):
    valid_email = is_valid_email(message.text)
    if valid_email==False:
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
        return 0
    try:
        await rq.add_mail(
                tg_id=int(message.from_user.id),
                mail=message.text
                )
    except Exception as e:
        logging.error(f"Enter user mail - {e}")
        return
    
    email_confirmed = (
        "[OK] **EMAIL ПІДТВЕРДЖЕНО**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📧 **Ваш email:** {message.text}\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    await message.answer(email_confirmed, parse_mode="Markdown")
    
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
async def enter_promo(message:Message, state: FSMContext):
    data = await state.get_data()
    itype = data.get("itype",0)
    await state.clear()
    await state.update_data(itype=itype)
    try:
        await rq.add_promo(
                tg_id = message.from_user.id,
                promo = message.text.upper()
                )
    except Exception as e:
        logging.error(f"enter_promo in dbase - {e}")
    
    promo_saved = (
        "[OK] **ПРОМОКОД ЗБЕРЕЖЕНО**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🎁 **Код:** {message.text.upper()}\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    await message.answer(promo_saved, parse_mode="Markdown")
        
    payment_method = (
        "\n[PAYMENT] **ОБЕРІТЬ СПОСІБ ОПЛАТИ**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🔹 **Доступні методи:**\n"
        "   💵 Криптовалюта (USDT TRC20)\n"
        "   [PAYMENT] Банківська карта\n\n"
        "👇 Оберіть зручний варіант:"
    )
    await message.answer(payment_method, parse_mode='Markdown', reply_markup=kb.keyboard_payselect)

@router.callback_query(F.data == "paymethod_crypto")
async def paymethod_crypto(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    data = await state.get_data()
    itype = data.get("itype",0)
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
async def paymethod_cash(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    data = await state.get_data()
    itype = data.get("itype",0)
    x = get_item(itype)
    
    processing_text = (
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "[SYNC] **ГЕНЕРАЦІЯ ПОСИЛАННЯ**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "⏳ Створюємо посилання для оплати...\n"
        "   Зачекайте кілька секунд\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    await callback.message.answer(processing_text, parse_mode="Markdown")
    
    try:
        id = callback.from_user.id
        price = await rq.go_pay(id)
        payment_ = get_url(
                id_tg=id,
                itype=itype,
                price=x["cost"]
                )
        payment_url = payment_["url"]
        payment_id = payment_["id"]

        payment_card_text = (
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "[PAYMENT] **ОПЛАТА КАРТКОЮ**\n"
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
                [InlineKeyboardButton(text="[PAYMENT] Оплатити картою", url=payment_url)]
            ])

        await callback.message.answer(payment_card_text, parse_mode='Markdown', reply_markup=keyboard)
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
        await callback.message.answer(error_text, parse_mode="Markdown")
        logging.error(f"callback paymethod_cash - {e}")

@router.callback_query(F.data == "pay_gopayusdt")
async def paymethod_cryptorecive(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    
    verification_text = (
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "🔍 **ПЕРЕВІРКА ОПЛАТИ**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "⏳ Очікуйте підтвердження...\n\n"
        "🔹 Перевіряємо blockchain\n"
        "🔹 Шукаємо вашу транзакцію\n"
        "🔹 Це може зайняти 1-5 хвилин\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "[INFO] Ви отримаєте повідомлення\n"
        "   як тільки оплата підтвердиться!\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    await callback.message.answer(verification_text, parse_mode="Markdown")
    
    data = await state.get_data()
    value = data.get("amount")
    logger.info(f"Starting payment verification for user {callback.from_user.id}, amount: {value[0]} USDT")
    
    callback.bot.session.payment_tracker.scan_payments(
                            tg_id=callback.from_user.id,
                            usdt=value[0],
                            code_id=value[1])

@router.callback_query(F.data == "pay_gopayinfo")
async def paymethod_cryptoinfo(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    
    crypto_info = (
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "ℹ️ **ПРО КРИПТО-ОПЛАТУ**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🪙 **Що таке USDT TRC20?**\n\n"
        "• USDT - цифровий долар ($1 = 1 USDT)\n"
        "• TRC20 - мережа TRON (швидка, дешева)\n"
        "• Комісія ~1-2 USDT\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "📱 **Як оплатити:**\n\n"
        "1️⃣ Скопіюйте адресу гаманця\n"
        "2️⃣ Відкрийте ваш крипто-гаманець\n"
        "   (Binance, Trust Wallet, тощо)\n"
        "3️⃣ Оберіть USDT в мережі TRC20\n"
        "4️⃣ Введіть ТОЧНУ суму з копійками\n"
        "5️⃣ Підтвердіть переказ\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "[WARNING] **ВАЖЛИВО!**\n\n"
        "‼️ Копійки (.XXX) - це ваш\n"
        "   унікальний ідентифікатор!\n\n"
        "‼️ Без точної суми оплата\n"
        "   НЕ буде зарахована!\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "📞 **Потрібна допомога?**\n"
        "   Менеджер: @OlezhaCrypto\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
    await callback.message.answer(crypto_info, parse_mode="Markdown")


def generate_unique_tail():
    past_tail = set(generated_tails)
    while True:
        tail = random.randint(1, 999)
        if tail not in past_tail:
            x_tail =  f"{tail:03d}"
            generated_tails.append(x_tail)
            return x_tail

def cost_tail(cost: int) -> (float, str):
    tail_str = generate_unique_tail()
    new_value = cost + int(tail_str) / 1000
    return new_value, tail_str


@router.chat_member()
async def handle_chat_member(update: ChatMemberUpdated, bot: Bot):
    if update.new_chat_member.status == 'member':
        user_id = update.new_chat_member.user.id
        chat_id = update.chat.id
        print(f"chat_id = {chat_id}, user = {user_id}")
        if chat_id == GROUP_IDS[0]: 
            date_exp = await rq.user_get_exptime(user_id)
            timeon = None
            if date_exp:
                timeon = date_exp - datetime.now()
                if timeon.seconds>10:
                    timeon = 1
            if date_exp==None or timeon==None:
                await bot.ban_chat_member(chat_id=chat_id, user_id=user_id)
                await bot.send_message(chat_id=chat_id, text=f"Hacker: {user_id}")
                #await asyncio.sleep(1)
                await bot.unban_chat_member(chat_id=chat_id, user_id=user_id) 
        print(f"member = {user_id}")








