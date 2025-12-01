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

# Роутер для воронки Yamato
yamato_router = Router()

# Шляхи до медіа (якщо є)
MEMES_DIR = Path(__file__).parent.parent / "boronkabotTELEGRAM-main" / "memes"
WELCOME_MEME = MEMES_DIR / "welcome_to_crypto.jpg"
TUTORIAL_COVER = MEMES_DIR / "tutorial_cover.jpg"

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
    """Schedule Block 3 (post-tutorial) 10 minutes after tutorial sent."""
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
    """Schedule Block 4 in 15 minutes, then chain Block 5."""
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
                [InlineKeyboardButton(text="Та давай вже залечу", callback_data="yamato_lets_go")],
                [InlineKeyboardButton(text="Хочу більше 🔥", callback_data="yamato_want_more")],
            ])
            await bot.send_message(
                chat_id,
                (
                    "💎 <b>Ну дивись, шо в нас є</b> 👇\n\n"
                    "🧩 Чек-лист — <b>як за 5 хв відсіяти скам-проекти</b>\n"
                    "💡 Кейс: чувак зробив <b>х3 за тиждень</b> безістерик і \"все пропало\"\n\n"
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
    """Schedule Block 5 in 30 minutes (emotional trigger)."""
    data = funnel_data.get(user_id, {})
    if data.get("block5_sent") or data.get("block5_scheduled"):
        return
    
    # Відзначаємо, що блок заплановано
    funnel_data[user_id]["block5_scheduled"] = True
    
    # Затримка 30 хвилин (1800 секунд)
    delay = 1800
    scheduled_time = datetime.now() + timedelta(seconds=delay)

    async def runner():
        try:
            await asyncio.sleep(delay)
            data = funnel_data.get(user_id, {})
            if data.get("funnel_completed") or data.get("survey_started") or data.get("block5_sent"):
                return
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Мені це треба 🔥", callback_data="yamato_need_this")]
            ])
            await bot.send_message(
                chat_id,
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
        [InlineKeyboardButton(text="Давай інфу 🔥", callback_data="yamato_get_info")],
        [InlineKeyboardButton(text="Та шо там у тебе?", callback_data="yamato_whats_inside")]
    ])
    
    # Надсилаємо картинку
    caption_text = (
        "Шо, бро, знову на інфоциганів натрапив? 😏\n"
        "Розслабся, тут без гівна.\n\n"
        "Я так само колись починав — без знань, без системи, просто вірив у меми про \"<i>туземун</i>\" 🚀\n\n"
        "Коротше, <b>свій чувак у крипті</b>.\n"
        "Тут усе чесно, без водички — чисто <b>практика, альфа і трохи фану</b> 😎\n\n"
        "Готовий зловити щось, що <b>реально працює</b>, а не чергову \"мотивуючу байку\"?"
    )

    try:
        if WELCOME_MEME.exists():
            await message.answer_photo(
                photo=FSInputFile(WELCOME_MEME),
                caption=caption_text,
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            logger.info(f"✅ YAMATO БЛОК 1 (local photo) відправлено користувачу {user_id}")
        else:
            await message.answer_photo(
                photo=URLInputFile("https://picsum.photos/seed/crypto-welcome/1200/800.jpg"),
                caption=caption_text,
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            logger.info(f"✅ YAMATO БЛОК 1 (URL photo) відправлено користувачу {user_id}")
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
            logger.error(f"❌ Помилка відправки БЛОК 1 текстом для {user_id}: {e2}")
    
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


# ==================== СТАРИЙ КОД (ВИДАЛИТИ) ====================
@yamato_router.message(CommandStart())
async def yamato_start_OLD(message: Message, state: FSMContext):
    user_id = message.from_user.id
    
    # Скидаємо попередній прогрес, дозволяючи пройти воронку заново
    if user_id in funnel_data:
        logger.info(f"� Скидаємо воронку для {user_id} - починаємо заново")
        _cancel_all(user_id)  # Скасовуємо всі заплановані повідомлення
        _reset_spam_protection(user_id)  # Скидаємо всі флаги захисту від спаму
        funnel_data.pop(user_id, None)
    
    user = await init_funnel_user(user_id)
    user["stage"] = "start"
    logger.info(f"👤 YAMATO FUNNEL: Користувач {user_id} (@{message.from_user.username}) починає воронку")
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Давай інфу 🔥", callback_data="yamato_get_info")],
        [InlineKeyboardButton(text="Та шо там у тебе?", callback_data="yamato_whats_inside")]
    ])
    
    # Надсилаємо картинку, якщо вона є та валідна; інакше — підстрахуємося URL або текстом
    caption_text = (
        "Шо, бро, знову на інфоциганів натрапив? 😏\n"
        "Розслабся, тут без гівна.\n\n"
        "Я так само колись починав — без знань, без системи, просто вірив у меми про \"<i>туземун</i>\" 🚀\n\n"
        "Коротше, <b>свій чувак у крипті</b>.\n"
        "Тут усе чесно, без водички — чисто <b>практика, альфа і трохи фану</b> 😎\n\n"
        "Готовий зловити щось, що <b>реально працює</b>, а не чергову \"мотивуючу байку\"?"
    )

    try:
        if WELCOME_MEME.exists():
            await message.answer_photo(
                photo=FSInputFile(WELCOME_MEME),
                caption=caption_text,
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            logger.info(f"✅ YAMATO БЛОК 1 (local photo) відправлено користувачу {user_id}")
        else:
            # Якщо локальної картинки нема — пробуємо URL як фолбек
            await message.answer_photo(
                photo=URLInputFile("https://picsum.photos/seed/crypto-welcome/1200/800.jpg"),
                caption=caption_text,
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            logger.info(f"✅ YAMATO БЛОК 1 (URL photo) відправлено користувачу {user_id}")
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
            logger.error(f"❌ Помилка відправки БЛОК 1 текстом для {user_id}: {e2}")
    
    await state.set_state(YamatoStates.start)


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


# ==================== БЛОК 2: Туторіал ====================
@yamato_router.callback_query(F.data.in_( ["yamato_get_info", "yamato_whats_inside"]))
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
        [InlineKeyboardButton(text="Давай туторіал 🎬", callback_data="yamato_get_tutorial")]
    ])

    try:
        caption = (
            "Та не парся, не буде лекцій і нудятини 😴\n\n"
            "Для тебе підготував короткий туторіал із <b>реально корисною інфою</b> — без води, без фігні, все як ти любиш 💪\n\n"
            "Хочеш розібратись, як зібрати свій крипто-портфель і <b>не злити</b> депозит після першої червоної свічки?\n\n"
            "Тут усе по-людському:\n"
            "✅ <b>10 хвилин чистої альфи</b>\n"
            "✅ Нічого зайвого\n"
            "✅ Після — вже будеш <b>на голову вищим за 80% новачків</b>\n\n"
            "Давай туторіал 👇"
        )

        if TUTORIAL_COVER.exists():
            await callback.message.answer_photo(
                photo=FSInputFile(TUTORIAL_COVER),
                caption=caption,
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            logger.info(f"✅ YAMATO БЛОК 2 (local photo) відправлено користувачу {user_id}")
        else:
            await callback.message.answer_photo(
                photo=URLInputFile("https://picsum.photos/seed/crypto-tutorial/1200/800.jpg"),
                caption=caption,
                reply_markup=keyboard,
                parse_mode="HTML",
            )
            logger.info(f"✅ YAMATO БЛОК 2 (URL photo) відправлено користувачу {user_id}")
    except Exception as e:
        logger.warning(f"⚠️ Не вдалось відправити фото БЛОК 2 для {user_id}: {e}. Надсилаю текстом.")
        try:
            await callback.message.answer(
                caption,
                reply_markup=keyboard,
                parse_mode="HTML",
            )
        except Exception as e2:
            logger.error(f"❌ Помилка БЛОК 2 (text fallback): {e2}")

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
            "💡 Майже готово, ще трохи...",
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
                "💡 Кейс: чувак зробив <b>х3 за тиждень</b> без істерик і \"все пропало\"\n\n"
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
@yamato_router.callback_query(F.data.in_(["yamato_lets_go", "yamato_want_more"]))
async def yamato_block5(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    user = await init_funnel_user(user_id)
    
    if user.get("block5_sent"):
        await callback.answer("✅ Вже надіслано!", show_alert=False)
        return
    
    # Захист від спаму
    if user.get("block5_processing"):
        await callback.answer("⏳ Зачекайте, обробляю попередній запит...", show_alert=True)
        return
    
    await callback.answer()
    user["block5_processing"] = True
    _cancel_task(user_id, "block5")
    
    # Повідомлення користувачу
    if not user.get("block5_wait_msg_sent"):
        wait_msg = await callback.message.answer(
            "⏳ Дай мені хвилинку, зараз розповім тобі щось важливе...", 
            parse_mode="HTML"
        )
        user["block5_wait_msg_id"] = wait_msg.message_id
        user["block5_wait_msg_sent"] = True
        await save_funnel_progress(user_id)
    
    # Затримка 15 хвилин
    await asyncio.sleep(900)
    
    # Проміжне повідомлення
    if not user.get("block5_sent") and not user.get("survey_started") and not user.get("interim_msg_3_sent"):
        await callback.message.answer(
            "💭 Знаєш, я тут подумав про одну річ...", 
            parse_mode="HTML"
        )
        user["interim_msg_3_sent"] = True
        await save_funnel_progress(user_id)
    
    # Ще 15 хвилин затримки (загалом 30 хвилин)
    await asyncio.sleep(900)
    
    # Відправляємо БЛОК 5, якщо користувач не пішов далі
    if not user.get("block5_sent") and not user.get("survey_started"):
        # Видаляємо wait message
        if user.get("block5_wait_msg_id"):
            try:
                await callback.message.bot.delete_message(callback.message.chat.id, user["block5_wait_msg_id"])
            except Exception:
                pass
        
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
        [InlineKeyboardButton(text="Я ще новачок 🍼", callback_data="yamato_exp_newbie")],
        [InlineKeyboardButton(text="Місяців 3–6", callback_data="yamato_exp_3-6")],
        [InlineKeyboardButton(text="Десь рік, уже шарю", callback_data="yamato_exp_1year")],
        [InlineKeyboardButton(text="Та я пережив LUNA, FTX і ще не здався 😂", callback_data="yamato_exp_veteran")]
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
        [InlineKeyboardButton(text="Інфоцигани", callback_data="yamato_pain_infoscam")],
        [InlineKeyboardButton(text="Зливи", callback_data="yamato_pain_losses")],
        [InlineKeyboardButton(text="Безсистемність", callback_data="yamato_pain_chaos")],
        [InlineKeyboardButton(text="Купа \"експертів\" із Telegram", callback_data="yamato_pain_experts")],
        [InlineKeyboardButton(text="Не знаю, з чого почати", callback_data="yamato_pain_start")],
        [InlineKeyboardButton(text="➡️ Далі", callback_data="yamato_pain_done")]
    ])
    
    await callback.message.answer(
        "<b>Respect</b> 🫡\n\n"
        "<b>3️⃣ Шо тебе більше всього бісить у крипті?</b>\n"
        "(можна кілька варіантів)",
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
        [InlineKeyboardButton(text="Пасивку без нервів 😌", callback_data="yamato_goal_passive")],
        [InlineKeyboardButton(text="Заробляти стабільно 📈", callback_data="yamato_goal_stable")],
        [InlineKeyboardButton(text="Потрапити в нормальну ком'юніті 💬", callback_data="yamato_goal_community")],
        [InlineKeyboardButton(text="Альфу та інсайти 😎", callback_data="yamato_goal_alpha")]
    ])
    
    await callback.message.answer(
        "Ага, <b>розумію тебе, бро</b> 💯\n\n"
        "<b>4️⃣ І головне — чого ти хочеш?</b>",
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
    
    # Відразу показуємо Блок 7 (соціальний proof + оплата)
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Я встигаю?", callback_data="yamato_am_i_in_time")],
        [InlineKeyboardButton(text="Та скільки можна, дайте доступ", callback_data="yamato_give_access")],
    ])
    
    await callback.message.answer(
        "<b>Ну шо, бро, коротко по фактах</b> 👇\n\n"
        "<b>Yamato</b> зараз відкрив <b>першу хвилю доступу</b> — і місць залишилось не так уже й багато.\n\n"
        "Хлопці та дівчата, що залетіли першими, вже підняли профіт і спокійно торгують без паніки.\n\n"
        "<b>Ми не беремо всіх підряд</b> — тільки тих, хто <b>реально хоче діяти</b>, а не \"ще почекаю\".\n\n"
        "Якщо відчуваєш, що пора нарешті вийти з кола зливів — <b>час діяти</b>.",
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
    
    # 🔥 КЛЮЧОВИЙ МОМЕНТ: тепер запускаємо ОСНОВНИЙ БОТ з оплатою
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Я з вами 💪", callback_data="yamato_proceed_to_payment")],
        [InlineKeyboardButton(text="Хочу уточнити деталі", callback_data="yamato_ask_details")]
    ])
    
    await callback.message.answer(
        "<b>Окей, без мінеральної водички.</b>\n\n"
        "<b>Yamato</b> — це закрите крипто-ком'юніті, де:\n"
        "💎 новачки <b>не губляться</b>,\n"
        "📊 трейдери <b>діляться альфою</b>,\n"
        "💬 ніхто не впарює \"поради\" за донати.\n\n"
        "🔐 <b>Підписка: $199 на 2 місяці.</b>\n"
        "Оплата — <b>крипта</b> або <b>картка</b>.\n\n"
        "Після цього отримаєш доступ до Notion-бази з усіма гайдами, кейсами, апдейтами, діскордом і закритим Telegram-каналом.\n\n"
        "<b>Ну шо, летимо?</b> 🚀",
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
    
    await callback.answer("Переходимо до оплати... 💳")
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
    manager_username = "YamatoSupport"  # Замінити на реальний юзернейм
    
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


# ==================== БЛОК 9: Онбординг після оплати ====================
async def send_onboarding(bot, tg_id: int, notion_link: str = "https://notion.so/yamato-start"):
    """
    Відправляє вітальне повідомлення після успішної оплати.
    Викликається з app/listener.py після підтвердження платежу.
    """
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Почати челендж 💪", url=notion_link)]
    ])
    
    try:
        await bot.send_message(
            tg_id,
            (
                "Вітаю, бро 🔥\n"
                "Ти офіційно став частиною спільноти <b>Yamato</b>.\n\n"
                "Почнемо з легкого — наш старт-челендж <b>\"7 днів до апгрейду\"</b>.\n\n"
                "💼 Щоденні короткі задачі\n"
                "💬 Поради від менторів\n"
                "⚡ Нові апдейти й альфа\n\n"
                "Готовий підняти скіли й не ловити FOMO?"
            ),
            reply_markup=keyboard,
            parse_mode="HTML",
        )
        logger.info(f"✅ YAMATO Онбординг (Блок 9) відправлено користувачу {tg_id}")
    except Exception as e:
        logger.error(f"❌ Помилка відправки онбордингу для {tg_id}: {e}")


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
                    logger.error(f"❌ Помилка відправки пропущеного блоку {block_key} для {user_id}: {e}")
        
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
                "💡 Кейс: чувак зробив <b>х3 за тиждень</b> без істерик і \"все пропало\"\n\n"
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

