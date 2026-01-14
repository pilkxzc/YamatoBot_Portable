"""
YAMATO FUNNEL - Воронка продажу перед основним ботом
Інтегрована версія для tbot_v1
"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import FSInputFile, URLInputFile
import asyncio
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
import random
from database.funnel_storage import FunnelStorage

logger = logging.getLogger(__name__)

# ==================== HELPER FUNCTIONS ====================

def handle_telegram_error(e: Exception, user_id: int, context: str = "") -> None:
    """
    Обробка помилок Telegram API
    Не логує ERROR для звичайних ситуацій (заблокований бот, не запущений)
    """
    error_msg = str(e).lower()
    
    if "chat not found" in error_msg:
        logger.warning(f"⚠️ [{context}] Користувач {user_id} не запустив бота")
    elif "bot was blocked" in error_msg or "blocked by user" in error_msg:
        logger.warning(f"⚠️ [{context}] Користувач {user_id} заблокував бота")
    elif "user is deactivated" in error_msg:
        logger.warning(f"⚠️ [{context}] Акаунт {user_id} деактивований")
    elif "forbidden" in error_msg:
        logger.warning(f"⚠️ [{context}] Немає доступу до {user_id}")
    else:
        logger.error(f"❌ [{context}] Помилка для {user_id}: {e}")

# ==================== END HELPER ====================

# Роутер для воронки Yamato
yamato_router = Router()

# Шляхи до медіа
MEMES_DIR = Path(__file__).parent.parent / "memes"
# Використовуємо лише 2 банери
BANER1 = MEMES_DIR / "baner1.png"  # БЛОК 1 (привітання)
BANER2 = MEMES_DIR / "baner2.png"  # БЛОК 2+ (туторіал та інше)

# Стани воронки
class YamatoStates(StatesGroup):
    start = State()
    tutorial_sent = State()
    after_tutorial = State()
    name_input = State()
    experience_select = State()
    pain_points_select = State()
    goal_select = State()
    ready_to_pay = State()
    completed = State()  # Новий стан: воронка пройдена, переходимо до основного бота
    confirm_restart = State()  # Підтвердження перезапуску воронки


# База даних воронки (в пам'яті, можна винести в Redis/DB)
funnel_data = {}
active_processes = {}


async def init_funnel_user(user_id: int):
    """Ініціалізує користувача у воронці (з БД якщо є)"""
    if user_id not in funnel_data:
        # Спробуємо завантажити з БД
        saved = await FunnelStorage.load_user_progress(user_id)
        if saved:
            funnel_data[user_id] = saved
            logger.info(f"🔄 Відновлено прогрес з БД для {user_id}: stage={saved.get('stage')}")
        else:
            funnel_data[user_id] = {
                "timestamp_start": datetime.now().isoformat(),
                "stage": "start",
                "funnel_completed": False
            }
            # Зберігаємо в БД
            await FunnelStorage.save_user_progress(user_id, "start", funnel_data[user_id])
    return funnel_data[user_id]


async def save_funnel_progress(user_id: int):
    """Зберегти поточний прогрес у БД"""
    if user_id in funnel_data:
        user = funnel_data[user_id]
        stage = user.get("stage", "start")
        await FunnelStorage.save_user_progress(user_id, stage, user)


def _set_task(user_id: int, key: str, task: asyncio.Task):
    """Register a scheduled task per-user and per-key; cancel previous if exists."""
    if user_id not in active_processes:
        active_processes[user_id] = {}
    prev = active_processes[user_id].get(key)
    if prev and not prev.done():
        prev.cancel()
    active_processes[user_id][key] = task


def _cancel_task(user_id: int, key: str):
    t = active_processes.get(user_id, {}).get(key)
    if t and not t.done():
        t.cancel()
    if user_id in active_processes and key in active_processes[user_id]:
        del active_processes[user_id][key]
    # Скасовуємо в БД
    asyncio.create_task(FunnelStorage.cancel_block(user_id, key))


def _cancel_all(user_id: int):
    for key, t in list(active_processes.get(user_id, {}).items()):
        if t and not t.done():
            t.cancel()
        del active_processes[user_id][key]
    # Скасовуємо всі в БД
    asyncio.create_task(FunnelStorage.cancel_all_blocks(user_id))


def _reset_spam_protection(user_id: int):
    """Скидає всі флаги захисту від спаму для користувача"""
    user = funnel_data.get(user_id)
    if not user:
        return
    
    # Список всіх флагів захисту
    spam_flags = [
        "block2_processing",
        "tutorial_processing",
        "block4_processing",
        "block5_processing",
        "survey_processing",
        "experience_processing",
        "pain_done_processing",
        "goal_processing",
        "conversion_processing",
        "payment_processing",
        "ask_details_processing",
    ]
    
    # Скидаємо всі флаги
    for flag in spam_flags:
        user.pop(flag, None)
    
    logger.info(f"🔄 Скинуто всі флаги захисту для користувача {user_id}")


def _schedule_block3(bot, chat_id: int, user_id: int):
    """🧠 БЛОК 3. Після туторіалу — зміна фокусу (⏰ +10 хв)"""
    data = funnel_data.get(user_id, {})
    if data.get("block3_sent") or data.get("block3_scheduled"):
        return
    
    # Відзначаємо, що блок заплановано
    funnel_data[user_id]["block3_scheduled"] = True
    
    # Затримка 10 хвилин (600 секунд)
    delay = 600
    scheduled_time = datetime.now() + timedelta(seconds=delay)

    async def runner():
        try:
            await asyncio.sleep(delay)
            data = funnel_data.get(user_id, {})
            if data.get("funnel_completed") or data.get("survey_started") or data.get("block3_sent"):
                return
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="👉 Покажи, шо там", callback_data="yamato_show_inside")]
            ])
            await bot.send_message(
                chat_id,
                (
                    "Зацінив? 👀\n\n"
                    "<b>Важливий момент:</b>\n"
                    "👉 у Yamato ми не даємо \"більше інфи\".\n"
                    "👉 Ми міняємо поведінку.\n\n"
                    "<b>Факт:</b>\n"
                    "— 64% нових учасників не роблять жодної угоди перші 3 дні\n"
                    "— бо вперше починають думати, а не реагувати\n\n"
                    "Хочеш побачити, як це працює зсередини?"
                ),
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            funnel_data[user_id]["block3_sent"] = True
            await save_funnel_progress(user_id)
            await FunnelStorage.mark_block_sent(user_id, "block3")
            _schedule_block4(bot, chat_id, user_id)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"❌ БЛОК 3 schedule/send error for {user_id}: {e}")

    _set_task(user_id, "block3", asyncio.create_task(runner()))
    # Зберігаємо в БД
    asyncio.create_task(FunnelStorage.schedule_block(user_id, "block3", scheduled_time))


def _schedule_block4(bot, chat_id: int, user_id: int):
    """💎 БЛОК 4. Снік-пік реальної роботи (⏰ +15 хв)"""
    data = funnel_data.get(user_id, {})
    if data.get("block4_sent") or data.get("block4_scheduled"):
        return
    
    # Відзначаємо, що блок заплановано
    funnel_data[user_id]["block4_scheduled"] = True
    
    # Затримка 15 хвилин (900 секунд)
    delay = 900
    scheduled_time = datetime.now() + timedelta(seconds=delay)

    async def runner():
        try:
            await asyncio.sleep(delay)
            data = funnel_data.get(user_id, {})
            if data.get("funnel_completed") or data.get("survey_started") or data.get("block4_sent"):
                return
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="👉 Та давай вже", callback_data="yamato_lets_go")],
                [InlineKeyboardButton(text="👉 Хочу більше 🔥", callback_data="yamato_want_more")],
            ])
            await bot.send_message(
                chat_id,
                (
                    "💎 <b>Ось що реально є в Yamato</b> 👇\n\n"
                    "🧩 <b>Чек-лист:</b>\n"
                    "5 питань, після яких 80% \"перспективних активів\" відпадають за 2 хвилини\n\n"
                    "📊 <b>Реальний кейс:</b>\n"
                    "Учасник з депозитом <b>$1 200</b>\n"
                    "— раніше: входи по новинах\n"
                    "— після 7 днів у спільноті: 0 імпульсивних угод\n\n"
                    "<b>Результат?</b>\n"
                    "❌ не x10\n"
                    "✅ не злив $300–500, як робив раніше\n\n"
                    "Це і є наша робота."
                ),
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            funnel_data[user_id]["block4_sent"] = True
            await save_funnel_progress(user_id)
            await FunnelStorage.mark_block_sent(user_id, "block4")
            _schedule_block5(bot, chat_id, user_id)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"❌ БЛОК 4 schedule/send error for {user_id}: {e}")

    _set_task(user_id, "block4", asyncio.create_task(runner()))
    asyncio.create_task(FunnelStorage.schedule_block(user_id, "block4", scheduled_time))


def _schedule_block5(bot, chat_id: int, user_id: int):
    """⚡ БЛОК 5. Емоція + логіка (миттєво без очікування)"""
    data = funnel_data.get(user_id, {})
    if data.get("block5_sent") or data.get("block5_scheduled"):
        return
    
    # Відзначаємо, що блок заплановано
    funnel_data[user_id]["block5_scheduled"] = True

    # Миттєва відправка без затримки
    delay = 0
    scheduled_time = datetime.now()

    async def runner():
        try:
            await asyncio.sleep(delay)
            data = funnel_data.get(user_id, {})
            if data.get("funnel_completed") or data.get("survey_started") or data.get("block5_sent"):
                return
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="👉 Мені це треба 🔥", callback_data="yamato_need_this")]
            ])
            await bot.send_message(
                chat_id,
                (
                    "Чесно, бро:\n"
                    "👉 проблема не в тому, що ти мало знаєш.\n\n"
                    "Проблема в тому, що в момент рішення ніхто не каже \"СТОП\".\n\n"
                    "<b>Yamato — це не просто чат.</b>\n"
                    "Це оточення, де:\n"
                    "— не штовхають у входи\n"
                    "— не ловлять FOMO\n"
                    "— нормально нічого не робити\n\n"
                    "Якщо хочеш не \"ще одну спробу\", а нормальний підхід — ти за адресою."
                ),
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            funnel_data[user_id]["block5_sent"] = True
            await save_funnel_progress(user_id)
            await FunnelStorage.mark_block_sent(user_id, "block5")
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"❌ БЛОК 5 schedule/send error for {user_id}: {e}")

    _set_task(user_id, "block5", asyncio.create_task(runner()))
    asyncio.create_task(FunnelStorage.schedule_block(user_id, "block5", scheduled_time))


def _schedule_block7(bot, chat_id: int, user_id: int):
    """Schedule Block 7 (social proof/deficit) - removed as it now shows immediately after survey."""
    # Блок 7 тепер показується одразу після анкетування
    # Ця функція залишена для сумісності, але не використовується
    pass


async def _start_fresh_funnel(message: Message, state: FSMContext):
    """Початок воронки з нуля"""
    user_id = message.from_user.id
    
    # Скидаємо попередній прогрес
    logger.info(f"🔄 Скидаємо воронку для {user_id} - починаємо заново")
    
    # 1. Скасовуємо всі заплановані задачі
    _cancel_all(user_id)
    
    # 2. Скидаємо флаги захисту від спаму (якщо є дані)
    if user_id in funnel_data:
        _reset_spam_protection(user_id)
    
    # 3. Видаляємо з пам'яті
    funnel_data.pop(user_id, None)
    
    # 4. Очищаємо БД
    await FunnelStorage.reset_user_progress(user_id)
    
    # 5. Очищаємо FSM state
    await state.clear()
    
    # Створюємо чистого користувача
    user = await init_funnel_user(user_id)
    user["stage"] = "start"
    logger.info(f"👤 YAMATO FUNNEL: Користувач {user_id} (@{message.from_user.username}) починає воронку")
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👉 Давай інфу 🔥", callback_data="yamato_get_info")],
        [InlineKeyboardButton(text="👉 Та шо тут?", callback_data="yamato_whats_here")]
    ])
    
    # Надсилаємо картинку - БЛОК 1 (⏰ 0:00)
    caption_text = (
        "Шо, бро, відчуття, що в крипті всі щось знають, а ти — постійно доганяєш? 😏\n"
        "Спокійно. Це норм.\n\n"
        "💸 90% людей зливають не через ринок, а через хаос у голові.\n\n"
        "Тут без інфоциганів і без \"ось сигнал — купуй\".\n"
        "👉 Ми не вчимо вгадувати.\n"
        "👉 Ми вчимо НЕ РОБИТИ ДУРНИХ ДІЙ.\n\n"
        "Хочеш подивитись, як це виглядає на практиці?"
    )

    try:
        if BANER1.exists():
            await message.answer_photo(
                photo=FSInputFile(BANER1),
                caption=caption_text,
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            logger.info(f"✅ БЛОК 1 (baner1.png) відправлено користувачу {user_id}")
        else:
            await message.answer(
                text=caption_text,
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            logger.info(f"✅ БЛОК 1 (текст) відправлено користувачу {user_id}")
    except Exception as e:
        logger.warning(f"⚠️ Не вдалось відправити фото БЛОК 1 для {user_id}: {e}. Надсилаю текстом.")
        try:
            await message.answer(
                text=caption_text,
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            logger.info(f"✅ YAMATO БЛОК 1 (text fallback) відправлено користувачу {user_id}")
        except Exception as e2:
            handle_telegram_error(e2, user_id, "БЛОК 1 FALLBACK")
    
    await state.set_state(YamatoStates.start)


# ==================== БЛОК 1: Привітання ====================
@yamato_router.message(CommandStart())
async def yamato_start(message: Message, state: FSMContext):
    user_id = message.from_user.id
    
    # Перевіряємо, чи є збережений прогрес
    existing_progress = await FunnelStorage.load_user_progress(user_id)
    
    if existing_progress and existing_progress.get("stage") != "start":
        # Є прогрес - питаємо, чи хоче перезапустити
        stage_name = existing_progress.get("stage", "невідомий")
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Так, почати спочатку", callback_data="yamato_confirm_restart_yes")],
            [InlineKeyboardButton(text="❌ Ні, продовжити з того місця", callback_data="yamato_confirm_restart_no")]
        ])
        
        await message.answer(
            "Привіт, бро! 👋\n\n"
            f"Бачу, ти вже проходив воронку (етап: <b>{stage_name}</b>).\n\n"
            "Хочеш почати все спочатку чи продовжити з того місця, де зупинився?",
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
        await state.set_state(YamatoStates.confirm_restart)
        return
    
    # Немає прогресу або це перший запуск - стартуємо воронку
    await _start_fresh_funnel(message, state)


# ==================== Обробники підтвердження перезапуску ====================
@yamato_router.callback_query(F.data == "yamato_confirm_restart_yes")
async def yamato_confirm_restart_yes(callback: CallbackQuery, state: FSMContext):
    """Користувач підтвердив перезапуск - скидаємо все"""
    await callback.answer("♻️ Скидаю прогрес...")
    await _start_fresh_funnel(callback.message, state)


@yamato_router.callback_query(F.data == "yamato_confirm_restart_no")
async def yamato_confirm_restart_no(callback: CallbackQuery, state: FSMContext):
    """Користувач хоче продовжити - відновлюємо прогрес"""
    user_id = callback.from_user.id
    await callback.answer("✅ Продовжуємо!")
    
    # Завантажуємо прогрес
    user = await init_funnel_user(user_id)
    stage = user.get("stage", "start")
    
    logger.info(f"📍 Відновлюємо користувача {user_id} на етапі: {stage}")
    
    # Відправляємо повідомлення залежно від етапу
    if stage == "start" or not user.get("block2_sent"):
        # Якщо ще не пройшов БЛОК 2
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Давай інфу 🔥", callback_data="yamato_get_info")],
            [InlineKeyboardButton(text="Та шо там у тебе?", callback_data="yamato_whats_inside")]
        ])
        await callback.message.answer(
            "Окей, продовжуємо! 👍\n"
            "Ти зупинився на початку. Натискай кнопку, щоб продовжити:",
            reply_markup=keyboard
        )
        await state.set_state(YamatoStates.start)
    
    elif stage == "tutorial_sent" or (user.get("tutorial_sent") and not user.get("block3_sent")):
        # Туторіал відправлено, чекаємо на блок 3
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Покажи, шо там", callback_data="yamato_show_inside")]
        ])
        await callback.message.answer(
            "Продовжуємо! 🔥\n"
            "Ти подивився туторіал. Готовий побачити, що всередині?",
            reply_markup=keyboard
        )
        await state.set_state(YamatoStates.after_tutorial)
    
    elif user.get("block3_sent") and not user.get("block4_sent"):
        # Блок 3 відправлено, чекаємо на блок 4
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Давай вже залечу", callback_data="yamato_lets_go")],
            [InlineKeyboardButton(text="Хочу більше 🔥", callback_data="yamato_want_more")]
        ])
        await callback.message.answer(
            "Продовжуємо! 💪\n"
            "Готовий до наступного кроку?",
            reply_markup=keyboard
        )
        await state.set_state(YamatoStates.after_tutorial)
    
    elif user.get("block4_sent") and not user.get("survey_started"):
        # Блок 4 відправлено, чекаємо початок опитування
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Мені це треба 🔥", callback_data="yamato_need_this")]
        ])
        await callback.message.answer(
            "Майже у фіналі! 🎯\n"
            "Готовий приєднатися?",
            reply_markup=keyboard
        )
    
    elif user.get("survey_started") and not user.get("experience"):
        # Анкета почалась, питаємо ім'я
        await callback.message.answer(
            "Продовжуємо анкету! 📝\n\n"
            "<b>1️⃣ Як тебе звати, бро?</b>\n"
            "(або як тебе кликати в чаті?)",
            parse_mode="HTML"
        )
        await state.set_state(YamatoStates.name_input)
    
    else:
        # Якщо щось незрозуміле - показуємо загальне повідомлення
        await callback.message.answer(
            "Продовжуємо! 🚀\n"
            "Напиши /start щоб почати заново, або просто продовжуй спілкування."
        )


# ==================== БЛОК 2: Туторіал / перший контакт (⏰ +30 сек) ====================
@yamato_router.callback_query(F.data.in_(["yamato_get_info", "yamato_whats_here"]))
async def yamato_block2(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)

    # Захист від спаму - перевіряємо чи вже обробляється запит
    if user.get("block2_processing"):
        await callback.answer("⏳ Зачекайте, обробляю попередній запит...", show_alert=True)
        return
    
    # Якщо БЛОК 2 вже був відправлений
    if user.get("block2_sent"):
        await callback.answer("✅ Туторіал вже надіслано!", show_alert=True)
        return
    
    user["block2_processing"] = True
    await save_funnel_progress(user_id)
    
    await callback.answer()
    user["button_clicked"] = callback.data
    
    # Відправляємо повідомлення очікування та зберігаємо його ID
    wait_msg = await callback.message.answer(
        "⏳ Секунду, готую для тебе щось цікаве...",
        parse_mode="HTML"
    )
    user["last_wait_message_id"] = wait_msg.message_id
    
    # Затримка 30 секунд
    await asyncio.sleep(30)
    
    # Видаляємо повідомлення очікування
    try:
        await callback.message.bot.delete_message(
            chat_id=callback.message.chat.id,
            message_id=wait_msg.message_id
        )
    except Exception:
        pass
    
    user["block2_sent"] = True
    user["block2_processing"] = False
    await save_funnel_progress(user_id)

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👉 Давай туторіал 🎬", callback_data="yamato_get_tutorial")]
    ])

    try:
        caption = (
            "🚀 <b>БЛОК 2. Туторіал / перший контакт</b>\n\n"
            "Без лекцій і води.\n\n"
            "Ось короткий туторіал — як зібрати портфель і не злити депозит після першої червоної свічки.\n\n"
            "Це не \"як заробити\".\n"
            "Це як <b>перестати шкодити собі</b>."
        )

        if BANER2.exists():
            await callback.message.answer_photo(
                photo=FSInputFile(BANER2),
                caption=caption,
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            logger.info(f"✅ БЛОК 2 (baner2.png) відправлено користувачу {user_id}")
        else:
            await callback.message.answer(
                text=caption,
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            logger.info(f"✅ БЛОК 2 (текст) відправлено користувачу {user_id}")
    except Exception as e:
        logger.warning(f"⚠️ Не вдалось відправити фото БЛОК 2 для {user_id}: {e}. Надсилаю текстом.")
        try:
            await callback.message.answer(
                caption,
                reply_markup=keyboard,
                parse_mode="HTML",
            )
        except Exception as e2:
            handle_telegram_error(e2, 0, "БЛОК 2 FALLBACK")

    user["block2_sent"] = True
    await state.set_state(YamatoStates.tutorial_sent)


# ==================== БЛОК 3: Після туторіалу ====================
@yamato_router.callback_query(F.data == "yamato_get_tutorial")
async def yamato_tutorial(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)
    
    if user.get("tutorial_sent"):
        await callback.answer("✅ Туторіал вже надіслано!", show_alert=False)
        return
    
    # Захист від спаму
    if user.get("tutorial_processing"):
        await callback.answer("⏳ Зачекайте, обробляю попередній запит...", show_alert=True)
        return
    
    await callback.answer()
    user["tutorial_processing"] = True
    user["tutorial_sent"] = datetime.now().isoformat()
    
    wait_msg = await callback.message.answer(
        "<b>Ось твій туторіал, бро!</b> 👇\n\n"
        "🎬 https://youtu.be/hkbP3SiUCEQ\n\n"
        "Дивись спокійно, після напишу 😉",
        parse_mode="HTML"
    )
    user["last_tutorial_msg_id"] = wait_msg.message_id
    
    # Проміжне повідомлення через 5 хвилин
    await asyncio.sleep(300)  # 5 хвилин
    
    # Перевіряємо, чи користувач не перейшов далі
    if not user.get("block3_sent") and not user.get("survey_started") and not user.get("interim_msg_1_sent"):
        await callback.message.answer(
            "💭 Сподіваюсь, тобі заходить...\n"
            "Зараз розкажу, що ще є 😉",
            parse_mode="HTML"
        )
        user["interim_msg_1_sent"] = True
        await save_funnel_progress(user_id)
    
    # Ще 5 хвилин затримки (загалом 10 хвилин)
    await asyncio.sleep(300)
    
    # Відправляємо БЛОК 3, якщо користувач не пішов далі
    if not user.get("block3_sent") and not user.get("survey_started"):
        bot = callback.message.bot
        chat_id = callback.message.chat.id
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Покажи, шо там", callback_data="yamato_show_inside")]
        ])
        
        await bot.send_message(
            chat_id,
            (
                "<b>Зацінив, бро?</b> 👀\n"
                "Це лише <i>початок</i> 😉\n\n"
                "Усередині <b>Yamato</b> — контент у <b>сотні разів глибший</b>, ніж ти побачив у цьому туторіалі.\n\n"
                "Там не \"як заробити\", а <b>як не злити</b>, коли всі інші панікують 💀\n\n"
                "Хочеш глянути, шо всередині Yamato?"
            ),
            reply_markup=keyboard,
            parse_mode="HTML",
        )
        user["block3_sent"] = True
        await save_funnel_progress(user_id)
        await FunnelStorage.mark_block_sent(user_id, "block3")
        
        # Плануємо БЛОК 4
        _schedule_block4(bot, chat_id, user_id)
    
    user["tutorial_processing"] = False
    await state.set_state(YamatoStates.after_tutorial)


# ==================== БЛОК 4: Показати контент ====================
@yamato_router.callback_query(F.data == "yamato_show_inside")
async def yamato_block4(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)
    
    if user.get("block4_sent"):
        await callback.answer("✅ Вже показав!", show_alert=False)
        return
    
    # Захист від спаму
    if user.get("block4_processing"):
        await callback.answer("⏳ Зачекайте, обробляю попередній запит...", show_alert=True)
        return
    
    await callback.answer()
    user["block4_processing"] = True
    
    # Скасовуємо можливий запланований Блок 4
    _cancel_task(user_id, "block4")
    
    # Повідомлення користувачу
    if not user.get("block4_wait_msg_sent"):
        wait_msg = await callback.message.answer(
            "⏳ Зачекай трохи, зараз покажу тобі щось крутe...",
            parse_mode="HTML"
        )
        user["block4_wait_msg_id"] = wait_msg.message_id
        user["block4_wait_msg_sent"] = True
        await save_funnel_progress(user_id)
    
    # Затримка 7 хвилин
    await asyncio.sleep(420)
    
    # Проміжне повідомлення
    if not user.get("block4_sent") and not user.get("survey_started") and not user.get("interim_msg_2_sent"):
        await callback.message.answer(
            "ℹ️ Майже готово, ще трохи...",
            parse_mode="HTML"
        )
        user["interim_msg_2_sent"] = True
        await save_funnel_progress(user_id)
    
    # Ще 8 хвилин затримки (загалом 15 хвилин)
    await asyncio.sleep(480)
    
    # Відправляємо БЛОК 4, якщо користувач не пішов далі
    if not user.get("block4_sent") and not user.get("survey_started"):
        # Видаляємо wait message
        if user.get("block4_wait_msg_id"):
            try:
                await callback.message.bot.delete_message(callback.message.chat.id, user["block4_wait_msg_id"])
            except Exception:
                pass
        
        user["block4_sent"] = True
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Та давай вже залечу", callback_data="yamato_lets_go")],
            [InlineKeyboardButton(text="Хочу більше 🔥", callback_data="yamato_want_more")]
        ])
        
        await callback.message.answer(
            text=(
                "💎 <b>Ну дивись, шо в нас є</b> 👇\n\n"
                "🧩 Чек-лист — <b>як за 5 хв відсіяти скам-проекти</b>\n"
                "ℹ️ Кейс: чувак зробив <b>х3 за тиждень</b> без істерик і \"все пропало\"\n\n"
                "І це лише <b>10%</b> від того, що ми даємо в Yamato.\n\n"
                "Тут усе просто:\n"
                "— <b>ніяких</b> курсів,\n"
                "— <b>ніяких</b> \"гуру\",\n"
                "— тільки <b>реальні люди</b>, що заробляють у крипті й діляться альфою.\n\n"
                "Шо, бро, тобі таке по душі? 😉"
            ),
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        await save_funnel_progress(user_id)
        await FunnelStorage.mark_block_sent(user_id, "block4")
        
        # Плануємо БЛОК 5
        _schedule_block5(callback.message.bot, callback.message.chat.id, user_id)
    
    user["block4_processing"] = False


# ==================== БЛОК 5: Емоційний тригер ====================
@yamato_router.callback_query(F.data.in_( ["yamato_lets_go", "yamato_want_more"] ))
async def yamato_block5(callback: CallbackQuery, state: FSMContext):
    """Блок 5 тепер відправляється одразу після кліку, без очікування."""
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)

    if user.get("block5_sent"):
        await callback.answer("✅ Вже надіслано!", show_alert=False)
        return

    if user.get("block5_processing"):
        await callback.answer("⏳ Зачекайте, обробляю попередній запит...", show_alert=True)
        return

    await callback.answer()
    user["block5_processing"] = True
    _cancel_task(user_id, "block5")

    # Миттєво відправляємо контент без затримок
    user["block5_sent"] = True

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Мені це треба 🔥", callback_data="yamato_need_this")]
    ])

    await callback.message.answer(
        "Слухай, бро, скажи чесно — скільки разів уже <i>\"починав із понеділка\"</i>? 😅\n\n"
        "<b>Крипта — це не рулетка і не марафон зливів.</b>\n"
        "Просто більшість не мають нормального оточення, яке підтримає, коли все летить у мінус.\n\n"
        "Ми в <b>Yamato</b> якраз говоримо про це — ми не просто чат, а місце, де ти відчуєш справжній \"смак\" крипти і досягнеш \"дзену\".\n\n"
        "Хочеш відчути себе частиною нашого ком'юніті, де замість \"зливайся\" кажуть <b>\"тримай лінію\"</b>? 💪",
        reply_markup=keyboard,
        parse_mode="HTML"
    )

    await save_funnel_progress(user_id)
    await FunnelStorage.mark_block_sent(user_id, "block5")

    user["block5_processing"] = False


# ==================== БЛОК 6: Анкетування — Ім'я ====================
@yamato_router.callback_query(F.data == "yamato_need_this")
async def yamato_survey_name(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)
    
    if user.get("survey_started"):
        await callback.answer("✅ Анкета вже надіслана!", show_alert=False)
        return
    
    # Захист від спаму
    if user.get("survey_processing"):
        await callback.answer("⏳ Зачекайте, обробляю попередній запит...", show_alert=True)
        return
    
    await callback.answer()
    user["survey_processing"] = True
    user["survey_started"] = True
    # Вимикаємо наступні автоворонки, щоб не спамити під час анкети
    _cancel_task(user_id, "block3")
    _cancel_task(user_id, "block4")
    _cancel_task(user_id, "block5")
    
    await callback.message.answer(
        "Ну давай, братан, зробимо маленький <b>\"KYC\"</b>, але по-нашому 😎\n"
        "Без паспортів, просто хочу зрозуміти, хто ти і як допомогти 👇\n\n"
        "<b>1️⃣ Як тебе звати, бро?</b>\n"
        "(або як тебе кликати в чаті?)",
        parse_mode="HTML"
    )
    
    user["survey_processing"] = False
    await state.set_state(YamatoStates.name_input)


# Отримання імені
@yamato_router.message(YamatoStates.name_input)
async def yamato_process_name(message: Message, state: FSMContext):
    user_id = message.from_user.id
    user = await init_funnel_user(user_id)
    
    user["name"] = message.text
    logger.info(f"👤 YAMATO: Користувач {user_id} -> {message.text}")
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Новачок", callback_data="yamato_exp_newbie")],
        [InlineKeyboardButton(text="3–6 місяців", callback_data="yamato_exp_3-6")],
        [InlineKeyboardButton(text="~рік", callback_data="yamato_exp_1year")],
        [InlineKeyboardButton(text="Пережив LUNA / FTX", callback_data="yamato_exp_veteran")]
    ])
    
    await message.answer(
        f"<b>Кайф, {message.text}!</b> 🤝\n\n"
        "<b>2️⃣ Скільки вже в крипті?</b>",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    
    await state.set_state(YamatoStates.experience_select)


# Досвід
@yamato_router.callback_query(F.data.startswith("yamato_exp_"))
async def yamato_experience(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)
    
    if user.get("experience"):
        await callback.answer("✅ Вже вибрано!", show_alert=False)
        return
    
    # Захист від спаму
    if user.get("experience_processing"):
        await callback.answer("⏳ Зачекайте, обробляю попередній запит...", show_alert=True)
        return
    
    await callback.answer()
    user["experience_processing"] = True
    user["experience"] = callback.data.replace("yamato_exp_", "")
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Зливи", callback_data="yamato_pain_losses")],
        [InlineKeyboardButton(text="Безсистемність", callback_data="yamato_pain_chaos")],
        [InlineKeyboardButton(text="Інфоцигани", callback_data="yamato_pain_infoscam")],
        [InlineKeyboardButton(text="Не знаю, з чого почати", callback_data="yamato_pain_start")],
        [InlineKeyboardButton(text="➡️ Далі", callback_data="yamato_pain_done")]
    ])
    
    await callback.message.answer(
        "<b>3️⃣ Що бісить найбільше?</b>",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    
    user["experience_processing"] = False
    await state.set_state(YamatoStates.pain_points_select)


# Pain points
@yamato_router.callback_query(F.data.startswith("yamato_pain_"), ~F.data.in_(["yamato_pain_done"]))
async def yamato_pain(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)
    
    if "pain_points" not in user:
        user["pain_points"] = []
    
    pain = callback.data.replace("yamato_pain_", "")
    
    if pain not in user["pain_points"]:
        user["pain_points"].append(pain)
        await callback.answer("Додано! ✅")
    else:
        await callback.answer("Вже вибрано!")


# Завершення pain points
@yamato_router.callback_query(F.data == "yamato_pain_done")
async def yamato_pain_done(callback: CallbackQuery, state: FSMContext):
    # Захист від спаму
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)
    
    if user.get("pain_done_processing"):
        await callback.answer("⏳ Зачекайте, обробляю попередній запит...", show_alert=True)
        return
    
    await callback.answer()
    user["pain_done_processing"] = True
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Менше помилок", callback_data="yamato_goal_less_errors")],
        [InlineKeyboardButton(text="Стабільності", callback_data="yamato_goal_stable")],
        [InlineKeyboardButton(text="Нормальне ком'юніті", callback_data="yamato_goal_community")],
        [InlineKeyboardButton(text="Логіку рішень", callback_data="yamato_goal_logic")]
    ])
    
    await callback.message.answer(
        "<b>4️⃣ Чого хочеш?</b>",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    
    user["pain_done_processing"] = False
    await state.set_state(YamatoStates.goal_select)


# ==================== БЛОК 7-8: Мета + Конверсія ====================
@yamato_router.callback_query(F.data.startswith("yamato_goal_"))
async def yamato_goal(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)
    
    if user.get("goal"):
        await callback.answer("✅ Мету вже вибрано!", show_alert=False)
        return
    
    # Захист від спаму
    if user.get("goal_processing"):
        await callback.answer("⏳ Зачекайте, обробляю попередній запит...", show_alert=True)
        return
    
    await callback.answer()
    user["goal_processing"] = True
    user["goal"] = callback.data.replace("yamato_goal_", "")
    user_name = user.get("name", "бро")
    
    # 🔥 Відправляємо НЕГАЙНО конверсійне повідомлення після завершення анкети
    await callback.message.answer(
        f"<b>Дякую, {user_name}!</b> 🔥\n\n"
        "Тепер я розумію, що тобі треба.\n"
        "<b>Yamato</b> — саме те місце, де ти знайдеш це.",
        parse_mode="HTML"
    )
    
    # 🔥 БЛОК 7. Соціальний доказ (⏰ після анкети)
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👉 Я встигаю?", callback_data="yamato_am_i_in_time")],
        [InlineKeyboardButton(text="👉 Дайте доступ", callback_data="yamato_give_access")],
    ])
    
    await callback.message.answer(
        "🔥 <b>Коротко і по фактах</b> 👇\n\n"
        "<b>Статистика Yamato за останній місяць:</b>\n"
        "— 41% учасників перестали входити в угоди \"по новинах\"\n"
        "— 0 сигналів у форматі \"купи зараз\"\n"
        "— основний фокус — <b>мінус хаос, мінус емоції</b>\n\n"
        "Ми не беремо всіх.\n"
        "Нам не потрібні люди \"а раптом\".\n\n"
        "Якщо хочеш систему, а не надію — тоді має сенс іти далі.",
        reply_markup=keyboard,
        parse_mode="HTML",
    )
    user["block7_sent"] = True
    user["goal_processing"] = False
    await save_funnel_progress(user_id)


# ==================== БЛОК 8: ОПЛАТА → Перехід до основного бота ====================
@yamato_router.callback_query(F.data.in_(["yamato_am_i_in_time", "yamato_give_access"]))
async def yamato_conversion(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)
    
    if user.get("conversion_sent"):
        await callback.answer("✅ Інфо вже надіслано!", show_alert=False)
        return
    
    # Захист від спаму
    if user.get("conversion_processing"):
        await callback.answer("⏳ Зачекайте, обробляю попередній запит...", show_alert=True)
        return
    
    await callback.answer()
    user["conversion_processing"] = True
    user["conversion_sent"] = True
    user["funnel_completed"] = True  # 🔥 Воронка завершена
    # Скасовуємо всі заплановані повідомлення, щоб не відволікати від оплати
    _cancel_all(user_id)
    
    logger.info(f"💰 YAMATO: Користувач {user_id} завершив воронку, переходимо до оплати")
    
    # 💰 БЛОК 8. ОПЛАТА / РЕАЛЬНА ЦІННІСТЬ (⏰ після кліку CTA)
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👉 Заходжу в Yamato 💪", callback_data="yamato_proceed_to_payment")],
        [InlineKeyboardButton(text="👉 Хочу уточнити деталі", callback_data="yamato_ask_details")]
    ])
    
    await callback.message.answer(
        "💰 <b>Без прикрас і без обіцянок.</b>\n\n"
        "$199 = 2 місяці Yamato.\n\n"
        "Це не \"доступ до чату\".\n"
        "Це 60 днів практичної крипто-навігації, де ми:\n\n"
        "🔹 показуємо, як приймаються рішення, а не \"що купити\"\n"
        "🔹 розбираємо конкретні кейси:\n"
        "   — чому в цей актив НЕ зайшли\n"
        "   — чому тут чекали\n"
        "   — чому тут вийшли без FOMO\n"
        "🔹 демонструємо механіки, а не читаємо лекції:\n"
        "   — як розпізнати момент, коли ринок \"шумить\"\n"
        "   — як НЕ реагувати на новини й твіти\n"
        "   — як фільтрувати 90% Telegram-контенту за кілька хвилин\n\n"
        "<b>У Yamato немає:</b>\n"
        "❌ \"x10 сигналів\"\n"
        "❌ \"купи прямо зараз\"\n"
        "❌ відповідальності за твої рішення\n\n"
        "<b>Але є:</b>\n"
        "✅ логіка\n"
        "✅ приклади\n"
        "✅ розбір дій — правильних і помилкових\n\n"
        "Ми показуємо, як думаємо і чому діємо саме так.\n"
        "А далі — вибір за тобою: копіювати підхід або ігнорувати.\n\n"
        "Якщо тобі потрібна конкретика замість шуму — тоді це має сенс.",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    
    user["conversion_processing"] = False
    await state.set_state(YamatoStates.completed)


# 🔥 ПЕРЕХІД ДО ОСНОВНОГО БОТА
@yamato_router.callback_query(F.data == "yamato_proceed_to_payment")
async def yamato_to_main_bot(callback: CallbackQuery, state: FSMContext):
    """Користувач натиснув 'Я з вами' — переводимо його до основного бота"""
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)
    
    # Захист від спаму
    if user.get("payment_processing"):
        await callback.answer("⏳ Зачекайте, обробляю попередній запит...", show_alert=True)
        return
    
    await callback.answer("Переходимо до оплати... [💳]")
    user["payment_processing"] = True
    
    # Очищаємо стан воронки
    await state.clear()
    
    logger.info(f"🔄 YAMATO → MAIN BOT: користувач {user_id} переходить до системи оплати")
    
    # Імпортуємо функцію оплати з основного бота (щоб уникнути circular import, робимо тут)
    from app import keyb_func as kf
    
    # Показуємо меню оплати з основного бота
    await callback.message.answer(
        "Виберіть та оплатіть тарифний план:", 
        reply_markup=await kf.keyb_pay()
    )
    
    logger.info(f"✅ Користувач {user_id} тепер в основній системі оплати")
    user["payment_processing"] = False


# 📞 ПЕРЕХІД ДО МЕНЕДЖЕРА
@yamato_router.callback_query(F.data == "yamato_ask_details")
async def yamato_ask_details(callback: CallbackQuery, state: FSMContext):
    """Користувач хоче уточнити деталі — переводимо до менеджера"""
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)
    
    # Захист від спаму
    if user.get("ask_details_processing"):
        await callback.answer("⏳ Зачекайте, обробляю попередній запит...", show_alert=True)
        return
    
    await callback.answer("З'єдную з менеджером...")
    user["ask_details_processing"] = True
    
    # TODO: Замінити на реальний юзернейм менеджера
    manager_username = "OlezhaCrypto"  # Замінити на реальний юзернейм
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Написати менеджеру", url=f"https://t.me/{manager_username}")],
        [InlineKeyboardButton(text="◀️ Повернутись до оплати", callback_data="yamato_proceed_to_payment")]
    ])
    
    await callback.message.answer(
        "Без проблем, бро! 👌\n\n"
        "Наш менеджер відповість на всі твої питання.\n"
        "Пиши йому в особисті — він онлайн і допоможе 💬",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    
    user["ask_details_processing"] = False
    logger.info(f"📞 Користувач {user_id} попросив зв'язатись з менеджером")


# ==================== 🎉 БЛОК 9: Онбординг після оплати (⏰ після оплати) ====================
async def send_onboarding(bot, tg_id: int, notion_link: str = "https://notion.so/yamato-start"):
    """
    Відправляє вітальне повідомлення після успішної оплати.
    Викликається з app/listener.py після підтвердження платежу.
    """
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👉 Почати челендж 💪", url=notion_link)]
    ])
    
    try:
        await bot.send_message(
            tg_id,
            (
                "Вітаю, бро 🔥\n\n"
                "Почнемо не з торгівлі.\n"
                "Почнемо з 7 днів очищення від хаосу.\n\n"
                "Готовий міняти підхід, а не шукати \"ще один сигнал\"?"
            ),
            reply_markup=keyboard,
            parse_mode="HTML",
        )
        logger.info(f"✅ YAMATO Онбординг (Блок 9) відправлено користувачу {tg_id}")
    except Exception as e:
        handle_telegram_error(e, tg_id, "ОНБОРДИНГ БЛОК 9")


# ==================== ВІДНОВЛЕННЯ ПРОГРЕСУ ПІСЛЯ ПЕРЕЗАПУСКУ ====================
async def restore_funnel_on_startup(bot):
    """
    Відновлює прогрес воронки після перезапуску бота:
    1. Завантажує всі збережені прогреси користувачів
    2. Знаходить пропущені блоки (які мали бути відправлені, але бот був офлайн)
    3. Відправляє пропущені блоки негайно
    4. Перепланує майбутні блоки
    """
    try:
        # 1. Завантажуємо всіх користувачів з БД
        all_users = await FunnelStorage.load_all_progress()
        for user_id, user_data in all_users.items():
            funnel_data[user_id] = user_data
        logger.info(f"🔄 Завантажено {len(all_users)} користувачів з БД")

        # 2. Знаходимо пропущені блоки
        now = datetime.now()
        pending_blocks = await FunnelStorage.get_pending_blocks(now)
        
        if pending_blocks:
            logger.info(f"📬 Знайдено {len(pending_blocks)} пропущених блоків")

            for block in pending_blocks:
                # FunnelStorage.get_pending_blocks() returns a list of tuples:
                # (tg_id, block_key, scheduled_time)
                # Unpack accordingly instead of treating the tuple as a dict.
                try:
                    user_id, block_key, scheduled_time = block
                except Exception:
                    logger.error(f"❌ Unexpected pending block format: {block}")
                    continue

                # Перевіряємо, чи користувач ще не завершив воронку
                user = funnel_data.get(user_id, {})
                if user.get("funnel_completed"):
                    await FunnelStorage.cancel_block(user_id, block_key)
                    continue

                # Відправляємо пропущений блок негайно
                logger.info(f"📤 Відправка пропущеного блоку {block_key} користувачу {user_id} (мав бути о {scheduled_time})")
                try:
                    await _send_missed_block(bot, user_id, block_key)
                    await FunnelStorage.mark_block_sent(user_id, block_key)
                except Exception as e:
                    handle_telegram_error(e, user_id, f"ВІДНОВЛЕННЯ {block_key.upper()}")
        
        # 3. Перепланувати майбутні блоки (якщо потрібно)
        # TODO: додати логіку перепланування залежно від стану користувача
        
        logger.info("✅ Відновлення прогресу воронки завершено")
    except Exception as e:
        logger.error(f"❌ Помилка відновлення прогресу: {e}")


async def _send_missed_block(bot, user_id: int, block_key: str):
    """Відправити пропущений блок"""
    user = funnel_data.get(user_id, {})
    
    if block_key == "block3":
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Покажи, шо там", callback_data="yamato_show_inside")]
        ])
        await bot.send_message(
            user_id,
            (
                "<b>Зацінив, бро?</b> 👀\n"
                "Це лише <i>початок</i> 😉\n\n"
                "Усередині <b>Yamato</b> — контент у <b>сотні разів глибший</b>, ніж ти побачив у цьому туторіалі.\n\n"
                "Там не \"як заробити\", а <b>як не злити</b>, коли всі інші панікують 💀\n\n"
                "Хочеш глянути, шо всередині Yamato?"
            ),
            reply_markup=keyboard,
            parse_mode="HTML",
        )
        user["block3_sent"] = True
        await save_funnel_progress(user_id)
    
    elif block_key == "block4":
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Та давай вже залечу", callback_data="yamato_lets_go")],
            [InlineKeyboardButton(text="Хочу більше 🔥", callback_data="yamato_want_more")],
        ])
        await bot.send_message(
            user_id,
            (
                "💎 <b>Ну дивись, шо в нас є</b> 👇\n\n"
                "🧩 Чек-лист — <b>як за 5 хв відсіяти скам-проекти</b>\n"
                "ℹ️ Кейс: чувак зробив <b>х3 за тиждень</b> без істерик і \"все пропало\"\n\n"
                "І це лише <b>10%</b> від того, що ми даємо в Yamato.\n\n"
                "Тут усе просто:\n"
                "— <b>ніяких</b> курсів,\n"
                "— <b>ніяких</b> \"гуру\",\n"
                "— тільки <b>реальні люди</b>, що заробляють у крипті й діляться альфою.\n\n"
                "Шо, бро, тобі таке по душі? 😉"
            ),
            reply_markup=keyboard,
            parse_mode="HTML",
        )
        user["block4_sent"] = True
        await save_funnel_progress(user_id)
    
    elif block_key == "block5":
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Мені це треба 🔥", callback_data="yamato_need_this")]
        ])
        await bot.send_message(
            user_id,
            (
                "Слухай, бро, скажи чесно — скільки разів уже <i>\"починав із понеділка\"</i>? 😅\n\n"
                "<b>Крипта — це не рулетка і не марафон зливів.</b>\n"
                "Просто більшість не мають нормального оточення, яке підтримає, коли все летить у мінус.\n\n"
                "Ми в <b>Yamato</b> якраз говоримо про це — ми не просто чат, а місце, де ти відчуєш справжній \"смак\" крипти і досягнеш \"дзену\".\n\n"
                "Хочеш відчути себе частиною нашого ком'юніті, де замість \"зливайся\" кажуть <b>\"тримай лінію\"</b>? 🚀"
            ),
            reply_markup=keyboard,
            parse_mode="HTML",
        )
        user["block5_sent"] = True
        await save_funnel_progress(user_id)
    
    elif block_key == "block7":
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Я встигаю?", callback_data="yamato_am_i_in_time")],
            [InlineKeyboardButton(text="Дайте доступ", callback_data="yamato_give_access")],
        ])
        await bot.send_message(
            user_id,
            (
                "<b>Ну шо, бро, коротко по фактах</b> 👇\n\n"
                "<b>Yamato</b> зараз відкрив <b>першу хвилю доступу</b> — і місць лишилось не так уже й багато.\n\n"
                "Хлопці та дівчата, що залетіли першими, вже:\n"
                "✅ <b>Підняли профіт</b> і спокійно торгують без паніки\n\n"
                "<b>Ми не беремо всіх підряд</b> — тільки тих, хто <b>реально хоче діяти</b>.\n\n"
                "Якщо відчуваєш, що пора нарешті вийти з кола зливів — <b>час діяти</b>."
            ),
            reply_markup=keyboard,
            parse_mode="HTML",
        )
        user["block7_sent"] = True
        await save_funnel_progress(user_id)


# ==================== 🔄 RE-ENGAGEMENT ГІЛКА ====================
# Для користувачів, які виявили зацікавлення, але не завершили воронку

def _schedule_reengagement_block1(bot, chat_id: int, user_id: int):
    """🔄 RE-ENGAGEMENT БЛОК 1. Перший контакт (⏰ через 8-10 годин)"""
    data = funnel_data.get(user_id, {})
    if data.get("reeng_block1_sent") or data.get("funnel_completed"):
        return
    
    # Затримка 8-10 годин (вибираємо випадково для більш природного відчуття)
    delay = random.randint(28800, 36000)  # 8-10 годин у секундах
    scheduled_time = datetime.now() + timedelta(seconds=delay)

    async def runner():
        try:
            await asyncio.sleep(delay)
            data = funnel_data.get(user_id, {})
            if data.get("funnel_completed") or data.get("reeng_block1_sent"):
                return
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="👉 Покажи на практиці", callback_data="reeng_show_practice")],
                [InlineKeyboardButton(text="👉 Окей, зрозумів", callback_data="reeng_understood")]
            ])
            
            await bot.send_message(
                chat_id,
                (
                    "ℹ️ Бачу, тебе зацікавила спільнота Yamato.\n"
                    "Маємо для тебе приємний бонус.\n\n"
                    "<b>3 питання, які більшість ігнорує — і саме через це втрачає гроші:</b>\n\n"
                    "1️⃣ Я реально заробляю — чи просто сподіваюсь \"швидко вистрілить\"?\n\n"
                    "2️⃣ Якщо ця угода піде в мінус — я знаю, що робити, чи просто панікую?\n\n"
                    "3️⃣ Я зараз дію з розумінням ринку — чи через нестачу грошей і страх втратити шанс?\n\n"
                    "Якщо ці питання дратують — вони якраз про те місце, де зазвичай і зливають."
                ),
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            funnel_data[user_id]["reeng_block1_sent"] = True
            await save_funnel_progress(user_id)
            await FunnelStorage.mark_block_sent(user_id, "reeng_block1")
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"❌ RE-ENG БЛОК 1 schedule/send error for {user_id}: {e}")

    _set_task(user_id, "reeng_block1", asyncio.create_task(runner()))
    asyncio.create_task(FunnelStorage.schedule_block(user_id, "reeng_block1", scheduled_time))


# RE-ENG Обробник кнопок БЛОК 1
@yamato_router.callback_query(F.data.in_(["reeng_show_practice", "reeng_understood"]))
async def reeng_block1_handler(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)
    
    if callback.data == "reeng_show_practice":
        await callback.answer("Готуємо наступний крок (кілька секунд)")
    else:
        await callback.answer("Ок, повернемось до теми пізніше")
    
    user["reeng_block1_clicked"] = callback.data
    
    # Планує БЛОК 2 - тепер з правильною логікою затримки
    _schedule_reengagement_block2(callback.message.bot, callback.message.chat.id, user_id, user["reeng_block1_clicked"])


def _schedule_reengagement_block2(bot, chat_id: int, user_id: int, user_choice: str):
    """🔄 RE-ENGAGEMENT БЛОК 2. Мікроурок / конкретика (⏰ ОДРАЗУ після кліку на блок 1)"""
    data = funnel_data.get(user_id, {})
    if data.get("reeng_block2_sent") or data.get("funnel_completed"):
        return

    async def runner():
        try:
            # Якщо вибрав "show_practice" - готуємо одразу, якщо "understood" - чекаємо 24 години
            if user_choice == "reeng_show_practice":
                # Посилаємо одразу без затримок
                pass
            else:
                # Затримка 24 години для варіанту "understood"
                await asyncio.sleep(86400)
            
            data = funnel_data.get(user_id, {})
            if data.get("funnel_completed") or data.get("reeng_block2_sent"):
                return
            
            if user_choice == "reeng_show_practice":
                # ✅ Основний варіант (якщо клікнув "Покажи на практиці")
                keyboard = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="👉 Подивитись відео 🎥", callback_data="reeng_watch_video")],
                    [InlineKeyboardButton(text="👉 Це про мою ситуацію", callback_data="reeng_my_situation")]
                ])
                
                message_text = (
                    "Ось конкретика 👇\n\n"
                    "<b>Коротке відео (3–4 хв):</b>\n"
                    "Як ми перевіряємо угоду перед входом,\n"
                    "щоб не втратити гроші, навіть якщо ринок \"виглядає перспективно\".\n\n"
                    "<b>У відео без філософії:</b>\n"
                    "• з чого реально почати, якщо немає великого депозиту\n"
                    "• як зрозуміти, що ти лізеш у ринок без готовності до мінуса\n"
                    "• простий чек: ти контролюєш ситуацію чи тебе веде емоція"
                )
            else:
                # ❌ Варіант Б (якщо клікнув "Окей, зрозумів") - отримає через 24 години
                keyboard = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="👉 Покажи приклад", callback_data="reeng_show_example")],
                    [InlineKeyboardButton(text="👉 Поки пропущу", callback_data="reeng_skip")]
                ])
                
                message_text = (
                    "Одна річ, яку майже ніхто не хоче чути.\n\n"
                    "<b>Найбільші втрати — не через ринок.</b>\n\n"
                    "А через момент, коли:\n"
                    "— грошей мало\n"
                    "— досвіду мало\n"
                    "— інформації багато, але вона суперечлива\n"
                    "— і хочеться \"нарешті зайти й відігратись\"\n\n"
                    "Саме в цей момент більшість і робить найгірші рішення."
                )
            
            await bot.send_message(
                chat_id,
                message_text,
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            funnel_data[user_id]["reeng_block2_sent"] = True
            await save_funnel_progress(user_id)
            await FunnelStorage.mark_block_sent(user_id, "reeng_block2")
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"❌ RE-ENG БЛОК 2 schedule/send error for {user_id}: {e}")

    _set_task(user_id, "reeng_block2", asyncio.create_task(runner()))
    
    # Розраховуємо час запуску залежно від вибору
    if user_choice == "reeng_show_practice":
        scheduled_time = datetime.now()  # Одразу
    else:
        scheduled_time = datetime.now() + timedelta(seconds=86400)  # Через 24 години
    
    asyncio.create_task(FunnelStorage.schedule_block(user_id, "reeng_block2", scheduled_time))


# RE-ENG Обробник кнопок БЛОК 2
@yamato_router.callback_query(F.data.in_(["reeng_watch_video", "reeng_my_situation", "reeng_show_example", "reeng_skip"]))
async def reeng_block2_handler(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)
    
    # Дамо миттєву відповідь користувачу, щоб кнопка не була "німою"
    if callback.data == "reeng_watch_video":
        await callback.answer("Відкриваю відео…")
    elif callback.data == "reeng_my_situation":
        await callback.answer("Ок, розберемо твою ситуацію")
    elif callback.data == "reeng_show_example":
        await callback.answer("Показую приклад")
    else:  # reeng_skip
        await callback.answer("Пропущено")

    user["reeng_block2_clicked"] = callback.data
    
    # Якщо пропустив - не планувати нічого далі
    if callback.data != "reeng_skip":
        _schedule_reengagement_block3(callback.message.bot, callback.message.chat.id, user_id)


def _schedule_reengagement_block3(bot, chat_id: int, user_id: int):
    """🔄 RE-ENGAGEMENT БЛОК 3. Факт без маніпуляції (⏰ 48-72 години)"""
    data = funnel_data.get(user_id, {})
    if data.get("reeng_block3_sent") or data.get("funnel_completed"):
        return
    
    # Затримка 48-72 години (вибираємо випадково)
    delay = random.randint(172800, 259200)  # 48-72 години у секундах
    scheduled_time = datetime.now() + timedelta(seconds=delay)

    async def runner():
        try:
            await asyncio.sleep(delay)
            data = funnel_data.get(user_id, {})
            if data.get("funnel_completed") or data.get("reeng_block3_sent"):
                return
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="👉 Хочу зрозуміти цей підхід", callback_data="reeng_understand_approach")],
                [InlineKeyboardButton(text="👉 Я ще думаю", callback_data="reeng_still_thinking")]
            ])
            
            await bot.send_message(
                chat_id,
                (
                    "Тепер без романтики. Факти 👇\n\n"
                    "<b>Засновник Yamato, Яків, втратив понад $30 000.</b>\n\n"
                    "Не за день.\n"
                    "Не на одному активі.\n\n"
                    "А через:\n"
                    "— входи без системи\n"
                    "— віру в \"експертів\"\n"
                    "— гонитву за швидким заробітком\n\n"
                    "Саме після цього з'явилась Yamato.\n"
                    "Не як \"ще один чат\",\n"
                    "а як спосіб не повторювати ці помилки знову."
                ),
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            funnel_data[user_id]["reeng_block3_sent"] = True
            await save_funnel_progress(user_id)
            await FunnelStorage.mark_block_sent(user_id, "reeng_block3")
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"❌ RE-ENG БЛОК 3 schedule/send error for {user_id}: {e}")

    _set_task(user_id, "reeng_block3", asyncio.create_task(runner()))
    asyncio.create_task(FunnelStorage.schedule_block(user_id, "reeng_block3", scheduled_time))


# RE-ENG Обробник кнопок БЛОК 3
@yamato_router.callback_query(F.data.in_(["reeng_understand_approach", "reeng_still_thinking"]))
async def reeng_block3_handler(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)
    
    await callback.answer("Прийнято — ще один м'який дожим буде за ~5–7 днів")
    await callback.message.answer(
        "✅ Зафіксував. Наступне повідомлення прилетить орієнтовно через 5–7 днів."
    )
    user["reeng_block3_clicked"] = callback.data
    
    # Планує фінальний блок
    _schedule_reengagement_block4(callback.message.bot, callback.message.chat.id, user_id)


def _schedule_reengagement_block4(bot, chat_id: int, user_id: int):
    """🔄 RE-ENGAGEMENT БЛОК 4. Фінальний софт-дожим (⏰ 5-7 днів)"""
    data = funnel_data.get(user_id, {})
    if data.get("reeng_block4_sent") or data.get("funnel_completed"):
        return
    
    # Затримка 5-7 днів (вибираємо випадково)
    delay = random.randint(432000, 604800)  # 5-7 днів у секундах
    scheduled_time = datetime.now() + timedelta(seconds=delay)

    async def runner():
        try:
            await asyncio.sleep(delay)
            data = funnel_data.get(user_id, {})
            if data.get("funnel_completed") or data.get("reeng_block4_sent"):
                return
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="👉 Зайти в Yamato", callback_data="yamato_proceed_to_payment")],
                [InlineKeyboardButton(text="👉 Залишу на потім", callback_data="reeng_later")]
            ])
            
            await bot.send_message(
                chat_id,
                (
                    "Скажу прямо.\n\n"
                    "<b>Yamato — не для всіх.</b>\n\n"
                    "Але якщо ти:\n"
                    "— втомився жити \"від можливості до можливості\"\n"
                    "— хочеш фінансової стабільності, а не разових удач\n"
                    "— хочеш жити нормально, дозволяти собі базові речі,\n"
                    "   а не постійно рахувати й обмежувати себе\n\n"
                    "Тоді ти вже розумієш, навіщо існує Yamato.\n\n"
                    "Двері відкриті. Ти знаєш, де нас знайти."
                ),
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            funnel_data[user_id]["reeng_block4_sent"] = True
            await save_funnel_progress(user_id)
            await FunnelStorage.mark_block_sent(user_id, "reeng_block4")
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"❌ RE-ENG БЛОК 4 schedule/send error for {user_id}: {e}")

    _set_task(user_id, "reeng_block4", asyncio.create_task(runner()))
    asyncio.create_task(FunnelStorage.schedule_block(user_id, "reeng_block4", scheduled_time))


# RE-ENG Обробник кнопки "Залишу на потім"
@yamato_router.callback_query(F.data == "reeng_later")
async def reeng_later_handler(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)
    
    await callback.answer("Ок, нагадувань більше не буде")
    await callback.message.answer(
        "Зрозумів. Повернутись можна у будь-який момент, напиши якщо знадобимось."
    )
    user["reeng_postponed"] = True
    await save_funnel_progress(user_id)
    logger.info(f"[RE-ENG] Користувач {user_id} відклав рішення")


