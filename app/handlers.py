from aiogram import Router,F, Bot
from aiogram.types import Message, CallbackQuery, InputFile, FSInputFile
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import app.keyboards as kb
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
from functools import wraps
generated_tails = deque(maxlen = 20)  #set()

load_dotenv()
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

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """
    Цей хендлер спрацює ТІЛЬКИ якщо Yamato воронка вже пройдена
    (yamato_router має вищий пріоритет і обробить /start першим для нових користувачів)
    """
    # Перевірка: чи користувач пройшов воронку Yamato
    from app.yamato_funnel import funnel_data
    user_id = message.from_user.id
    
    # Якщо користувач НЕ пройшов воронку — yamato_router вже обробив /start
    # Цей код спрацює тільки для тих, хто ВЖЕ пройшов воронку
    if user_id in funnel_data and funnel_data[user_id].get("funnel_completed"):
        # Користувач вже пройшов воронку — показуємо основне меню
        await message.answer("З поверненням! 👋", reply_markup=kb.keyboard_main)
        await state.clear()
        await rq.set_user(tg_id=message.from_user.id, 
                          user_name=message.from_user.full_name, 
                          price_plan=199)
    
    # Перевірка: чи має користувач оплачену підписку без отриманих посилань
    try:
        data = await rq.menu_subscribe(user_id)
        if data and data.get("type") == True:
            tg_link = data["text"][0] if len(data["text"]) > 0 else None
            disc_link = data["text"][1] if len(data["text"]) > 1 else None
            
            # Якщо є посилання, автоматично відправляємо
            if tg_link or disc_link:
                logger.info(f"📤 Автоматична відправка посилань користувачу {user_id} після /start")
                
                if tg_link:
                    try:
                        # Перевіряємо чи користувач в групі
                        group_id = GROUP_IDS[0] if GROUP_IDS else None
                        in_group = False
                        if group_id:
                            try:
                                cm = await message.bot.get_chat_member(group_id, user_id)
                                status_str = str(getattr(cm, "status", "")).lower()
                                in_group = any(k in status_str for k in ["member", "administrator", "creator"]) and not any(k in status_str for k in ["left", "kicked"])
                            except:
                                pass
                        
                        if not in_group:
                            await message.answer(
                                f"💬 <b>Telegram група</b>\n\n"
                                f"🔗 Ваше запрошення:\n{tg_link}\n\n"
                                f"⚠️ Це посилання одноразове!",
                                parse_mode="HTML"
                            )
                            logger.info(f"✅ Telegram посилання надіслано користувачу {user_id}")
                    except Exception as e:
                        logger.error(f"❌ Помилка відправки Telegram посилання: {e}")
                
                if disc_link:
                    try:
                        await message.answer(
                            f"🎮 <b>Discord</b>\n\n"
                            f"🔗 Ваше запрошення:\n{disc_link}\n\n"
                            f"⚠️ Це посилання одноразове!",
                            parse_mode="HTML"
                        )
                        logger.info(f"✅ Discord посилання надіслано користувачу {user_id}")
                    except Exception as e:
                        logger.error(f"❌ Помилка відправки Discord посилання: {e}")
    except Exception as e:
        logger.error(f"❌ Помилка перевірки підписки при /start: {e}")
    
    # Якщо користувач НЕ в funnel_data — yamato_router обробить його першим
    # Тому тут нічого не робимо (цей хендлер просто не спрацює)

@router.message(F.text=="💳 Оплата")
async def main_pay(message:Message, state:FSMContext):
    await state.clear()
    await message.answer("Виберіть та оплатіть тарифний план:", 
                         reply_markup= await kf.keyb_pay())

@router.message(F.text=="💬 Підтримка")
async def main_support(message:Message, state:FSMContext):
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

@router.message(F.text=="⭐ Особистий кабінет")
async def main_subs(message:Message, state:FSMContext):
    await state.clear()
    await message.answer(f"👤 особистий кабінет, вітаємо {message.from_user.full_name}")
    data = await rq.menu_subscribe(message.from_user.id)
    if data:
        if data["type"]==False:
            await message.answer(data["text"])
            #await main_pay(message, state)
        elif data["type"]==True:
            tg_link = data["text"][0] if len(data["text"])>0 else None
            disc_link = data["text"][1] if len(data["text"])>1 else None

            # Показуємо інвайт у Telegram тільки якщо користувач ще НЕ в групі
            if tg_link:
                try:
                    group_id = GROUP_IDS[0]
                    cm = await message.bot.get_chat_member(group_id, message.from_user.id)
                    status_str = str(getattr(cm, "status", "")).lower()
                    in_group = any(k in status_str for k in ["member", "administrator", "creator"]) and not any(k in status_str for k in ["left", "kicked"])
                except Exception:
                    in_group = False
                if not in_group:
                    await message.answer(
                        f"� <b>Telegram група</b>\n\n"
                        f"�🔗 Ваше запрошення до групи:\n{tg_link}\n\n"
                        f"⚠️ Це посилання одноразове.",
                        parse_mode="HTML"
                    )

            if disc_link:
                await message.answer(
                    f"🎮 <b>Discord</b>\n\n"
                    f"🔗 Ваше запрошення до Discord:\n{disc_link}\n\n"
                    f"⚠️ Це посилання одноразове.",
                    parse_mode="HTML"
                )
            d = await rq.user_get_exptime(tg_id=message.from_user.id)
            diff = d - datetime.now()
            hours = diff.seconds // 3600
            result = f"⏰ залишилось: {diff.days}днів {hours}години\n"
            result += f"⏰ Закінчується : {d.strftime('%d.%m.%Y %H:%M')}\n"
            await message.answer(result)


@router.message(F.text == "💬 Чат")
async def handle_chatAI(message: Message, state: FSMContext):
    # AI Chat temporarily disabled
    await message.answer(
        "🚧 Чат з AI тимчасово недоступний.\n"
        "Використовуйте інші функції бота.",
        reply_markup=kb.keyboard_main
    )
    return
    # Original code commented out:
    # await state.set_state(ChatStates.in_chat)
    # await state.update_data(history=[])
    # await message.answer("Запитуйте:")

@router.message(Command("admin"))
async def admin_panel(message: Message):
    if message.from_user.id in ADMIN_IDS:
        await message.answer("admin_panel, select action", reply_markup=kb.keyboard_admin)
    else:
        await message.answer("У вас нет доступа к админ панели")


@router.message(StateFilter('gen_answer'))
async def msg_busy(message:Message):
    await message.reply("wait....")

def manage_history(history, user, assistant):
    history.append({"role": "user", "content": user})
    history.append({"role": "assistant", "content": assistant})
    return history

@router.message(ChatStates.in_chat)
async def generate_message(message:Message, state: FSMContext):
    # AI Chat disabled - notify user
    await message.answer(
        "🚧 Чат з AI тимчасово недоступний.\n"
        "Використовуйте кнопку 'війти з чату' щоб повернутись до меню.",
        reply_markup=kb.keyboard_llm
    )
    return
    # Original code below is disabled:
    """
    await message.bot.send_chat_action(
        chat_id=message.chat.id,
        action="typing"
    )
    await state.set_state("gen_answer")

    data = await state.get_data()
    history = data.get("history", [])
    updated_history = history  # Initialize to avoid UnboundLocalError
    # print(history)
    try:
        result = None
        result = await create_response(message.text,
                        history=history)
        updated_history = manage_history(history=history, user=message.text, assistant=result)
        await state.update_data(history=updated_history)
    except Exception as e:
        await message.answer("Вибачте, сталась помилка. Перевірте налаштування OpenAI API ключа.")    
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
    """



@router.callback_query(F.data == "llm_exit")
async def exit_chat(callback: CallbackQuery, state: FSMContext):
    # AI Chat disabled - just clear state
    await state.clear()
    await callback.message.edit_text("✅ Ви вийшли з чату")
    await callback.message.answer(
        "Виберіть дію:",
        reply_markup=kb.keyboard_main
    )
    await callback.answer()

@router.callback_query(F.data == "llm_clear")
async def clear_chat_history(callback: CallbackQuery, state: FSMContext):
    # AI Chat disabled - no history to clear
    await callback.message.answer("🚧 Чат з AI тимчасово недоступний")
    await callback.answer()
    # Original: await state.update_data(history=[])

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
        await callback.message.answer("✅  Count Users:")
        count = await rq.get_userspayed_count()
        text = f" кількість проплачених користувачів = {count} 👤"
        await callback.message.answer(text)
    else:
        logger.info(f"hacker = {callback.from_user.id}")
 
@router.callback_query(F.data == "admin_countulastweek")
async def admin_countulastweek(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("✅  Count Users last week:")
    count = await rq.get_userspayed_countweek()
    text = f" кількість проплачених користувачів = {count} 👤"
    await callback.message.answer(text)

@router.callback_query(F.data == "admin_countutoday")
async def admin_countutoday(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("✅  Count Users ToDay:")
    count = await rq.get_userspayed_today()
    text = f" кількість проплачених користувачів = {count} 👤"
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
        #     text = f"👤 User ID: '{user_id}', 🟢 Active\n"
        #     text += f"✅  Реєстрація: {start_time.strftime('%d.%m.%Y %H:%M')}\n"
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
        text = f"👤 User ID: '{user_id}', 🟢 Active\n"
        text += f"✅  Реєстрація: {start_time.strftime('%d.%m.%Y %H:%M')}\n"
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
                    #text1 += f"• {x[0]:10}  =  {x[1]:5} 👤 \n"
                    promo = x[0]
                    count = x[1]
                    text1 += f"• {promo.ljust(12)} = {str(count).rjust(5)} 👤\n"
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
                await callback.message.answer(f"✅  зареєструвались в боті за сьогодні = {result} 👤\n")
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
                await callback.message.answer(f"✅  зареєструвались в боті(весь час) = {result} 👤\n")
        except Exception as e:
            logger.error(f"admin_reg all time - {e}")

@router.callback_query(F.data == "admin_addinfluencer")
async def admin_addinfluencer(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    if callback.from_user.id in ADMIN_IDS:
        await callback.message.answer("✅ Введіть інфлюєнсера контакти тг в форматі: \ninfluencer_code:tg_code")
        await callback.message.answer("Приклад \nyamato:434929647")
        await state.set_state(ChatStates.admin_setpromo)

@router.message(ChatStates.admin_setpromo)
async def def_admin_setid(message:Message, state: FSMContext):
    await state.clear()
    if message.from_user.id in ADMIN_IDS:
        # Validate input format
        if ":" not in message.text:
            await message.answer(
                "❌ Неправильний формат!\n"
                "Використовуйте: promo_code:tg_id\n"
                "Приклад: SALE2024:123456789"
            )
            return
        
        parts = message.text.split(":", 1)
        if len(parts) != 2:
            await message.answer("❌ Помилка формату. Використовуйте: promo_code:tg_id")
            return
        
        promo_code, tg_id_str = parts
        promo_code = promo_code.strip()
        tg_id_str = tg_id_str.strip()
        
        # Validate tg_id is numeric
        if not tg_id_str.isdigit():
            await message.answer(f"❌ Telegram ID має бути числом, отримано: {tg_id_str}")
            return
        
        print(f"____ {promo_code}  - {tg_id_str}")
        result = await rq.insert_influencer(
                tg_id = int(tg_id_str),
                promo_code = promo_code.upper()
                )
        if result:
            await message.answer("✅ Done")
        else:
            await message.answer("❌ Error")

@router.callback_query(F.data == "admin_reginfluencer")
async def admin_reginfluencer(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    result = await rq.get_all_influencers()
    text1 = "[✅] ID : Promo \n"
    if result:
        for x in result:
            text1 += f"👤{x.tg_id}\t:\t{x.promo_code}\n"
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
            await message.answer("👤 Вітаю Вас, виберіть дію", reply_markup=kb.keyboard_ipanel)
 
@router.callback_query(F.data == "ipanel_countcusers")
async def ipanel_countcusers(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    result = await rq.get_promo_code_by_tg_id(int(callback.from_user.id))
    if result:
        count = await rq.count_users_by_promo(result)
        if count:
            text1 = f"✅  {count} користувачів"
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
        if m <= 1:
            await callback.message.answer(f"💵 Обрано тариф на {m} місяць")
        else:
            await callback.message.answer(f"💵 Обрано тариф на {m} місяці")
        await rq.add_user_if_notexists(
                tg_id=callback.from_user.id, 
                name=full_name,
                price_plan=x['cost'],
                day_plan=x['days']
                )
        await callback.message.answer("📥 Вкажіть E-mail для отримання доступу")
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
        await message.answer("⚡️ Вибачте але це не mail, введіть коректний:")
        return 0
    try:
        await rq.add_mail(
                tg_id=int(message.from_user.id),
                mail=message.text
                )
    except Exception as e:
        logging.error(f"Enter user mail - {e}")
        return
    await message.answer(f"✉️  mail:  {message.text}")
    await message.answer("💸 Введіть промокод:")
    await state.set_state(ChatStates.input_promo)


@router.message(ChatStates.input_promo)
async def enter_promo(message:Message, state: FSMContext):
    data = await state.get_data()
    itype = data.get("itype",0)
    await state.clear()
    await state.update_data(itype=itype)
    try:
        #await message.answer(f"ℹ️  promo = {message.text}")
        await rq.add_promo(
                tg_id = message.from_user.id,
                promo = message.text.upper()
                )
    except Exception as e:
        logging.error(f"enter_promo  in dbase-  {e}")
        
    text1 = "Виберіть тип оплати"
    await message.answer(text1,  parse_mode='Markdown', reply_markup=kb.keyboard_payselect)

@router.callback_query(F.data == "paymethod_crypto")
async def paymethod_crypto(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    data = await state.get_data()
    itype = data.get("itype",0)
    x = get_item(itype)
    print("___________________\n")
    print(f"itype = {itype}, x = {x}")
    #key = "TJ22qz2AGLQX5dM6yuRTuWvhH6YgMbppN4"
    
    value = cost_tail(x["cost"])
    
    text1 = (
        "💳 <b>Оплата USDT (TRC20)</b>\n\n"
        "📍 <b>Адреса гаманця:</b>\n"
        f"<code>{WALLET}</code>\n\n"
        "💰 <b>Сума до оплати:</b>\n"
        f"<b>{value[0]}</b> USDT\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "⚠️ <b>ВАЖЛИВО!</b>\n"
        "• Обов'язково використовуйте мережу <b>TRC20</b>\n"
        "• Вказуйте суму <b>точно до 3-го знаку</b>\n"
        "• Від точності суми залежить успішність платежу\n\n"
        "✅ Після відправки очікуйте підтвердження протягом кількох хвилин"
    )
    
    await state.update_data(amount = value)
    await callback.message.answer(text1, reply_markup=kb.keyboard_gopayUSDT, parse_mode="HTML")

@router.callback_query(F.data == "paymethod_cash")
async def paymethod_cash(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    data = await state.get_data()
    itype = data.get("itype",0)
    x = get_item(itype)
    #await state.clear()
    await callback.message.answer("🔔 формуємо посилання. хвилинку....")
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

        text1 = f"💵 Тариф = *{price}$* "
        logger.info(f"cost = {price}, url = {payment_url[:10]}")
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="💳 Оплатити", url=payment_url)]
            ])

        await callback.message.answer(text1,  parse_mode='Markdown', reply_markup=keyboard)
    except Exception as e:
        logging.error(f"callback paymethod_cash - {e}")

@router.callback_query(F.data == "pay_gopayusdt")
async def paymethod_cryptorecive(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("✅  Очікуйте перевірку оплати")
    data = await state.get_data()
    value = data.get("amount")
    print(value)
    callback.bot.session.payment_tracker.scan_payments(
                            tg_id=callback.from_user.id,
                            usdt=value[0],
                            code_id=value[1])

@router.callback_query(F.data == "pay_gopayinfo")
async def paymethod_cryptoinfo(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    
    info_text = (
        "💎 <b>Оплата криптовалютою (USDT TRC20)</b>\n\n"
        "📋 <b>Як це працює:</b>\n"
        "1️⃣ Ви отримуєте адресу гаманця\n"
        "2️⃣ Ви отримуєте точну суму з копійками\n"
        "3️⃣ Робите переказ USDT в мережі <b>TRC20</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "⚠️ <b>ДУЖЕ ВАЖЛИВО!</b>\n\n"
        "🔑 <b>Копійки — це ваш унікальний ID!</b>\n"
        "Саме за ними система визначає вашу оплату.\n\n"
        "✅ Вказуйте суму <b>точно до третього знаку</b>\n"
        "✅ Перевіряйте кожну цифру перед відправкою\n"
        "✅ Використовуйте тільки мережу TRC20\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "💬 <b>Підтримка:</b> @OlezhaCrypto\n"
        "Зв'яжіться, якщо виникли питання!"
    )
    
    await callback.message.answer(info_text, parse_mode="HTML")


def generate_unique_tail():
    past_tail = set(generated_tails)
    while True:
        tail = random.randint(1, 999)
        if tail not in past_tail:
            x_tail =  f"{tail:03d}"
            generated_tails.append(x_tail)
            return x_tail

def cost_tail(cost: int) -> tuple[float, str]:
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








