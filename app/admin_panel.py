"""
ADMIN PANEL для Yamato Bot
Управління користувачами, ручна видача доступу, відправка блоків воронки
"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import logging
from datetime import datetime, timedelta
import database.requests as rq
from app.util import load_settings
from app.yamato_funnel import funnel_data, send_onboarding
from database.funnel_storage import FunnelStorage

logger = logging.getLogger(__name__)

admin_router = Router()

# Завантаження адмінів
settings = load_settings()
ADMIN_IDS = settings.get("admin_id", [])

# FSM стани для адмін-команд
class AdminStates(StatesGroup):
    # Grant access flow
    grant_user_id = State()
    grant_days = State()
    # Send block flow
    wait_block_user_id = State()
    wait_block_number = State()
    # Info flow
    info_user_id = State()
    # Reset funnel flow
    reset_user_id = State()


def is_admin(user_id: int) -> bool:
    """Перевірка, чи користувач є адміном"""
    return user_id in ADMIN_IDS


# ==================== ГОЛОВНЕ МЕНЮ ====================
@admin_router.message(Command("admin"))
async def admin_menu(message: Message, state: FSMContext):
    user_id = message.from_user.id
    
    if not is_admin(user_id):
        await message.answer("⛔ У вас немає доступу до адмін-панелі.")
        return
    
    await state.clear()

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="[USER] Видати доступ вручну", callback_data="admin_grant_access")],
        [InlineKeyboardButton(text="📨 Надіслати блок воронки", callback_data="admin_send_block")],
        [InlineKeyboardButton(text="[STATS] Інфо про користувача", callback_data="admin_user_info")],
        [InlineKeyboardButton(text="👥 Усі користувачі", callback_data="admin_users")],
        [InlineKeyboardButton(text="[SYNC] Скинути воронку юзера", callback_data="admin_reset_funnel")],
        [InlineKeyboardButton(text="📋 Статистика", callback_data="admin_stats")],
    ])

    await message.answer(
        "<b>🔧 Адмін-панель Yamato</b>\n\n"
        "Оберіть дію:",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


# ==================== КОРИСТУВАЧІ ====================
PAGE_SIZE = 10

async def _render_users_page(cb_msg, page: int = 1):
    """Render paginated users list with inline buttons."""
    if page < 1:
        page = 1
    total = await rq.get_users_count()
    pages = max((total + PAGE_SIZE - 1) // PAGE_SIZE, 1)
    if page > pages:
        page = pages
    users = await rq.get_users_page(page, PAGE_SIZE)
    lines = [f"👥 <b>Усі користувачі</b> (стор. {page}/{pages})\n"]
    kb_rows = []
    for u in users:
        name = u.get("name") or "—"
        tg_id = u["tg_id"]
        label = f"{name} • {tg_id}"
        kb_rows.append([InlineKeyboardButton(text=label, callback_data=f"admin_user_card:{tg_id}:{page}")])
    nav = []
    if page > 1:
        nav.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"admin_users_page:{page-1}"))
    nav.append(InlineKeyboardButton(text="🏠 Меню", callback_data="admin_back"))
    if page < pages:
        nav.append(InlineKeyboardButton(text="➡️ Далі", callback_data=f"admin_users_page:{page+1}"))
    keyboard = InlineKeyboardMarkup(inline_keyboard=kb_rows + [nav])
    text = "\n".join(lines)
    try:
        await cb_msg.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
    except Exception:
        await cb_msg.answer(text, parse_mode="HTML", reply_markup=keyboard)


@admin_router.callback_query(F.data == "admin_users")
async def admin_users_list(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ заборонено", show_alert=True)
        return
    await callback.answer()
    await _render_users_page(callback.message, 1)


@admin_router.callback_query(F.data.startswith("admin_users_page:"))
async def admin_users_page(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ заборонено", show_alert=True)
        return
    await callback.answer()
    try:
        page = int(callback.data.split(":")[1])
    except Exception:
        page = 1
    await _render_users_page(callback.message, page)


@admin_router.callback_query(F.data.startswith("admin_user_card:"))
async def admin_user_card(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ заборонено", show_alert=True)
        return
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    await callback.answer()
    # Build user card
    name_email = await rq.get_email_name_to_id(tg_id)
    name = name_email[0] if name_email else "—"
    email = name_email[1] if name_email else "—"
    sub = await rq.menu_subscribe(tg_id)
    status = "Неактивна"
    expires = "—"
    tg_link = "—"
    disc_link = "—"
    if sub:
        if sub.get("type"):
            status = "Активна"
            tg_link = sub["text"][0] if sub.get("text") else "—"
            if sub.get("text") and len(sub["text"])>1:
                disc_link = sub["text"][1]
            d = await rq.user_get_exptime(tg_id)
            if d:
                expires = d.strftime('%d.%m.%Y %H:%M')
    promo = await rq.get_promo_code_by_tg_id(tg_id)
    text = (
        f"[USER] <b>Користувач</b>: <code>{tg_id}</code>\n"
        f"📛 Ім'я: {name}\n"
        f"📧 Email: {email}\n"
        f"🏷️ Промо: {promo or '—'}\n\n"
        f"🎟️ Підписка: <b>{status}</b>\n"
        f"⏰ Діє до: {expires}\n\n"
        f"🔗 TG: {tg_link}\n"
        f"🧩 Discord: {disc_link}\n"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ До списку", callback_data=f"admin_users_page:{ref_page}")],
        [InlineKeyboardButton(text="🏠 Меню", callback_data="admin_back")]
    ])
    try:
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=kb)
    except Exception:
        await callback.message.answer(text, parse_mode="HTML", reply_markup=kb)


@admin_router.callback_query(F.data == "admin_back")
async def admin_back(callback: CallbackQuery, state: FSMContext):
    # Повернення до головного меню з callback: перевіряємо доступ по callback.from_user
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ заборонено", show_alert=True)
        return
    await callback.answer()
    await state.clear()
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="[USER] Видати доступ вручну", callback_data="admin_grant_access")],
        [InlineKeyboardButton(text="📨 Надіслати блок воронки", callback_data="admin_send_block")],
        [InlineKeyboardButton(text="[STATS] Інфо про користувача", callback_data="admin_user_info")],
        [InlineKeyboardButton(text="� Усі користувачі", callback_data="admin_users")],
        [InlineKeyboardButton(text="�[SYNC] Скинути воронку юзера", callback_data="admin_reset_funnel")],
        [InlineKeyboardButton(text="📋 Статистика", callback_data="admin_stats")],
    ])
    try:
        await callback.message.edit_text(
            "<b>🔧 Адмін-панель Yamato</b>\n\nОберіть дію:",
            reply_markup=keyboard,
            parse_mode="HTML",
        )
    except Exception:
        # Якщо редагування неможливе (старе повідомлення), надішлемо нове
        await callback.message.answer(
            "<b>🔧 Адмін-панель Yamato</b>\n\nОберіть дію:",
            reply_markup=keyboard,
            parse_mode="HTML",
        )


# ==================== ВИДАТИ ДОСТУП ВРУЧНУ ====================
@admin_router.callback_query(F.data == "admin_grant_access")
async def grant_access_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    await callback.message.answer(
        "[USER] <b>Видача доступу</b>\n\n"
        "Надішліть Telegram ID користувача:",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.grant_user_id)


@admin_router.message(AdminStates.grant_user_id)
async def grant_access_get_days(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    
    try:
        user_id = int(message.text.strip())
        await state.update_data(target_user_id=user_id)
        
        await message.answer(
            f"[OK] Користувач: <code>{user_id}</code>\n\n"
            "[SCHEDULE] Надішліть кількість днів підписки:",
            parse_mode="HTML"
        )
        await state.set_state(AdminStates.grant_days)
    except ValueError:
        await message.answer("[ERROR] Некоректний ID. Спробуйте ще раз:")


@admin_router.message(AdminStates.grant_days)
async def grant_access_execute(message: Message, state: FSMContext):
    logger.info(f"🔧 Admin grant_access_execute triggered for user {message.from_user.id}")
    
    if not is_admin(message.from_user.id):
        logger.warning(f"[WARNING] Non-admin {message.from_user.id} tried to execute grant access")
        return
    
    try:
        logger.info(f"📝 Processing days input: '{message.text}'")
        days = int(message.text.strip())
        data = await state.get_data()
        target_user_id = data["target_user_id"]
        
        logger.info(f"[TARGET] Granting {days} days access to user {target_user_id}")
        
        # Видаємо доступ через listener логіку (створення інвайтів)
        from app.listener import PaymentListener
        
        # Імітуємо успішну оплату для ручної видачі
        bot = message.bot
        
        # Створюємо інвайти в групу/Discord
        expiration = datetime.now() + timedelta(days=days)
        group_id = settings.get("group_id", [])[0] if settings.get("group_id") else None
        thread_id = settings.get("group_threads", {}).get("main")  # ID топіку/гілки
        
        invite_link = None
        if group_id:
            try:
                # Створюємо ОДНОРАЗОВИЙ invite link
                invite = await bot.create_chat_invite_link(
                    chat_id=group_id,
                    name=f"Access for user {target_user_id}",
                    expire_date=expiration,
                    member_limit=1  # ОДНОРАЗОВЕ посилання
                )
                invite_link = invite.invite_link
                logger.info(f"[OK] Створено одноразовий invite link для {target_user_id}: {invite_link}")
            except Exception as e:
                logger.error(f"[ERROR] Помилка створення invite link: {e}")
                logger.error(f"Переконайтесь, що бот є адміністратором групи {group_id} з правом 'Invite users'")
                await message.answer(
                    f"[WARNING] Не вдалося створити запрошення!\n"
                    f"Бот не має прав адміна в групі або не може генерувати інвайти.\n\n"
                    f"Користувач {target_user_id} додано в БД, але інвайт треба створити вручну.",
                    parse_mode="HTML"
                )
        
        # Створюємо Discord invite через глобальний listener
        if hasattr(bot, 'payment_listener') and bot.payment_listener:
            await bot.payment_listener.create_invite_discord(target_user_id, days)
            logger.info(f"📤 Запит на Discord invite відправлено для {target_user_id}")
        else:
            logger.warning(f"[WARNING] Payment listener недоступний для створення Discord invite")
        
        # Запис у БД
        await rq.add_userpayes(
            tg_id=target_user_id,
            price_plan=0,  # Ручна видача
            day_plan=days,
            tg_link=invite_link or "",
            disc_link=""  # Буде встановлено через Redis callback
        )
        
        # Надсилаємо онбординг
        notion_url = "https://notion.so/yamato-start"
        onboarding_sent = False
        telegram_invite_sent = False
        user_blocked_bot = False
        
        try:
            await send_onboarding(bot, target_user_id, notion_url)
            onboarding_sent = True
            logger.info(f"[OK] Онбординг надіслано користувачу {target_user_id}")
        except Exception as e:
            error_msg = str(e)
            if "Forbidden: bot was blocked by the user" in error_msg:
                user_blocked_bot = True
                logger.warning(f"[WARNING] Користувач {target_user_id} заблокував бота - не можемо надіслати онбординг")
            elif "Bad Request: chat not found" in error_msg:
                user_blocked_bot = True
                logger.warning(f"[WARNING] Чат з користувачем {target_user_id} не знайдено - він не розпочав діалог з ботом")
            else:
                logger.error(f"[ERROR] Помилка відправки онбордингу для {target_user_id}: {e}")
        
        # Надсилаємо Telegram інвайт
        if invite_link:
            try:
                await bot.send_message(
                    target_user_id,
                    f"💬 <b>Telegram група</b>\n\n"
                    f"🔗 Ваше запрошення до групи:\n{invite_link}\n\n"
                    f"[WARNING] Це посилання одноразове.",
                    parse_mode="HTML"
                )
                telegram_invite_sent = True
                logger.info(f"[OK] Telegram інвайт надіслано користувачу {target_user_id}")
            except Exception as e:
                error_msg = str(e)
                if "Forbidden: bot was blocked by the user" in error_msg:
                    user_blocked_bot = True
                    logger.warning(f"[WARNING] Користувач {target_user_id} заблокував бота - не можемо надіслати Telegram інвайт")
                elif "Bad Request: chat not found" in error_msg:
                    user_blocked_bot = True
                    logger.warning(f"[WARNING] Чат з користувачем {target_user_id} не знайдено - він не розпочав діалог з ботом")
                else:
                    logger.error(f"[ERROR] Помилка відправки Telegram інвайту для {target_user_id}: {e}")
        
        # Формуємо звіт для адміна
        status_report = f"[OK] <b>Доступ видано!</b>\n\n"
        status_report += f"[USER] Користувач: <code>{target_user_id}</code>\n"
        status_report += f"[SCHEDULE] Днів: {days}\n\n"
        
        if user_blocked_bot:
            status_report += f"[WARNING] <b>УВАГА!</b> Проблема з доставкою повідомлень!\n\n"
            status_report += f"📝 <b>Відправте користувачу вручну:</b>\n"
            if invite_link:
                status_report += f"🔗 Telegram: <code>{invite_link}</code>\n"
            status_report += f"🎮 Discord: https://discord.gg/[код_буде_створено]\n\n"
            status_report += f"❓ <b>Можливі причини:</b>\n"
            status_report += f"   • Користувач заблокував бота\n"
            status_report += f"   • Користувач не розпочав діалог з ботом\n"
            status_report += f"   • Користувач видалив чат\n\n"
            status_report += f"[INFO] Попросіть користувача написати /start боту"
        else:
            status_report += f"📨 Онбординг: {'[OK] надіслано' if onboarding_sent else '[ERROR] помилка'}\n"
            status_report += f"🔗 Telegram інвайт: {'[OK] надіслано' if telegram_invite_sent else '[ERROR] помилка'}\n"
            status_report += f"🎮 Discord інвайт: ⏳ створюється"
        
        await message.answer(status_report, parse_mode="HTML")
        logger.info(f"[OK] Admin notification sent about access grant for user {target_user_id}")
        
        await state.clear()
        logger.info(f"[CLEANUP] State cleared for admin {message.from_user.id}")
        
    except ValueError as e:
        logger.error(f"[ERROR] Invalid days input from admin {message.from_user.id}: '{message.text}' - {e}")
        await message.answer("[ERROR] Некоректне число днів. Введіть ціле число:")
    except Exception as e:
        logger.error(f"[ERROR] Critical error in grant_access_execute: {e}", exc_info=True)
        await message.answer(
            f"[ERROR] <b>Критична помилка!</b>\n\n"
            f"Не вдалося видати доступ користувачу.\n"
            f"Помилка: <code>{str(e)}</code>\n\n"
            f"[INFO] Зверніться до розробника.",
            parse_mode="HTML"
        )
        await state.clear()
        
    except ValueError:
        await message.answer("[ERROR] Некоректна кількість днів. Введіть число:")
    except Exception as e:
        logger.error(f"Помилка видачі доступу: {e}")
        await message.answer(f"[ERROR] Помилка: {e}")
        await state.clear()


# ==================== НАДІСЛАТИ БЛОК ВОРОНКИ ====================
@admin_router.callback_query(F.data == "admin_send_block")
async def send_block_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    await callback.message.answer(
        "📨 <b>Надіслати блок воронки</b>\n\n"
        "Введіть Telegram ID користувача:",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.wait_block_user_id)


@admin_router.message(AdminStates.wait_block_user_id)
async def send_block_choose(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    
    try:
        user_id = int(message.text.strip())
        await state.update_data(block_target_user=user_id)
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="1️⃣ Привітання", callback_data="send_block_1"),
                InlineKeyboardButton(text="2️⃣ Туторіал", callback_data="send_block_2"),
            ],
            [
                InlineKeyboardButton(text="3️⃣ Після туторіалу", callback_data="send_block_3"),
                InlineKeyboardButton(text="4️⃣ Снік-пік", callback_data="send_block_4"),
            ],
            [
                InlineKeyboardButton(text="5️⃣ Емоційний тригер", callback_data="send_block_5"),
                InlineKeyboardButton(text="6️⃣ Анкета", callback_data="send_block_6"),
            ],
            [
                InlineKeyboardButton(text="7️⃣ Соцдоказ", callback_data="send_block_7"),
                InlineKeyboardButton(text="8️⃣ Конверсія", callback_data="send_block_8"),
            ],
            [InlineKeyboardButton(text="9️⃣ Онбординг", callback_data="send_block_9")],
            [InlineKeyboardButton(text="[ERROR] Скасувати", callback_data="admin_cancel")],
        ])
        
        await message.answer(
            f"[OK] Користувач: <code>{user_id}</code>\n\n"
            "Оберіть блок для надсилання:",
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
    except ValueError:
        await message.answer("[ERROR] Некоректний ID. Спробуйте ще раз:")


@admin_router.callback_query(F.data.startswith("send_block_"))
async def send_block_execute(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ заборонено", show_alert=True)
        return
    
    data = await state.get_data()
    target_user = data.get("block_target_user")
    
    if not target_user:
        await callback.answer("[ERROR] Помилка: користувач не вибраний", show_alert=True)
        return
    
    block_num = callback.data.split("_")[-1]
    bot = callback.message.bot
    
    try:
        # Імпорт блоків з воронки
        from aiogram.types import FSInputFile, URLInputFile
        from pathlib import Path
        
        MEMES_DIR = Path(__file__).parent.parent / "boronkabotTELEGRAM-main" / "memes"
        WELCOME_MEME = MEMES_DIR / "welcome_to_crypto.jpg"
        TUTORIAL_COVER = MEMES_DIR / "tutorial_cover.jpg"
        
        sent = False
        
        if block_num == "1":
            # Блок 1: Привітання
            caption = (
                "Шо, бро, знову на інфоциганів натрапив? 😏\n"
                "Розслабся, тут без гівна.\n\n"
                "Я так само колись починав — без знань, без системи, просто вірив у меми про \"<i>туземун</i>\" [START]\n\n"
                "Коротше, <b>свій чувак у крипті</b>.\n"
                "Тут усе чесно, без водички — чисто <b>практика, альфа і трохи фану</b> 😎\n\n"
                "Готовий зловити щось, що <b>реально працює</b>, а не чергову \"мотивуючу байку\"?"
            )
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Давай інфу 🔥", callback_data="yamato_get_info")],
                [InlineKeyboardButton(text="Та шо там у тебе?", callback_data="yamato_whats_inside")]
            ])
            
            try:
                if WELCOME_MEME.exists():
                    await bot.send_photo(target_user, photo=FSInputFile(WELCOME_MEME), caption=caption, reply_markup=keyboard, parse_mode="HTML")
                else:
                    await bot.send_photo(target_user, photo=URLInputFile("https://picsum.photos/seed/crypto-welcome/1200/800.jpg"), caption=caption, reply_markup=keyboard, parse_mode="HTML")
                sent = True
            except:
                await bot.send_message(target_user, caption, reply_markup=keyboard, parse_mode="HTML")
                sent = True
        
        elif block_num == "2":
            # Блок 2: Туторіал
            caption = (
                "Та не парся, не буде лекцій і нудятини 😴\n\n"
                "Для тебе підготував короткий туторіал із <b>реально корисною інфою</b> — без води, без фігні, все як ти любиш 💪\n\n"
                "Хочеш розібратись, як зібрати свій крипто-портфель і <b>не злити</b> депозит після першої червоної свічки?\n\n"
                "Тут усе по-людському:\n"
                "[OK] <b>10 хвилин чистої альфи</b>\n"
                "[OK] Нічого зайвого\n"
                "[OK] Після — вже будеш <b>на голову вищим за 80% новачків</b>\n\n"
                "Давай туторіал 👇"
            )
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Давай туторіал 🎬", callback_data="yamato_get_tutorial")]
            ])
            try:
                if TUTORIAL_COVER.exists():
                    await bot.send_photo(target_user, photo=FSInputFile(TUTORIAL_COVER), caption=caption, reply_markup=keyboard, parse_mode="HTML")
                else:
                    await bot.send_photo(target_user, photo=URLInputFile("https://picsum.photos/seed/crypto-tutorial/1200/800.jpg"), caption=caption, reply_markup=keyboard, parse_mode="HTML")
                sent = True
            except:
                await bot.send_message(target_user, caption, reply_markup=keyboard, parse_mode="HTML")
                sent = True
        
        elif block_num == "3":
            # Блок 3: Після туторіалу
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Покажи, шо там", callback_data="yamato_show_inside")]
            ])
            await bot.send_message(
                target_user,
                (
                    "<b>Зацінив, бро?</b> 👀\n"
                    "Це лише <i>початок</i> 😉\n\n"
                    "Усередині <b>Yamato</b> — контент у <b>сотні разів глибший</b>, ніж ти побачив у цьому туторіалі.\n\n"
                    "Там не \"як заробити\", а <b>як не злити</b>, коли всі інші панікують 💀\n\n"
                    "Хочеш глянути, шо всередині Yamato?"
                ),
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            sent = True
        
        elif block_num == "4":
            # Блок 4: Снік-пік
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Та давай вже залечу", callback_data="yamato_lets_go")],
                [InlineKeyboardButton(text="Хочу більше 🔥", callback_data="yamato_want_more")]
            ])
            await bot.send_message(
                target_user,
                (
                    "💎 <b>Ну дивись, шо в нас є</b> 👇\n\n"
                    "🧩 Чек-лист — <b>як за 5 хв відсіяти скам-проекти</b>\n"
                    "[INFO] Кейс: чувак зробив <b>х3 за тиждень</b> без істерик і \"все пропало\"\n\n"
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
            sent = True
        
        elif block_num == "5":
            # Блок 5: Емоційний тригер
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Мені це треба 🔥", callback_data="yamato_need_this")]
            ])
            await bot.send_message(
                target_user,
                (
                    "Слухай, бро, скажи чесно — скільки разів уже <i>\"починав із понеділка\"</i>? 😅\n\n"
                    "<b>Крипта — це не рулетка і не марафон зливів.</b>\n"
                    "Просто більшість не мають нормального оточення, яке підтримає, коли все летить у мінус.\n\n"
                    "Ми в <b>Yamato</b> якраз говоримо про це — ми не просто чат, а місце, де ти відчуєш справжній \"смак\" крипти і досягнеш \"дзену\".\n\n"
                    "Хочеш відчути себе частиною нашого ком'юніті, де замість \"зливайся\" кажуть <b>\"тримай лінію\"</b>? [START]"
                ),
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            sent = True
        
        elif block_num == "6":
            # Блок 6: Анкета (старт)
            await bot.send_message(
                target_user,
                (
                    "Ну давай, братан, зробимо маленький <b>\"KYC\"</b>, але по-нашому 😎\n"
                    "Без паспортів, просто хочу зрозуміти, хто ти і як допомогти 👇\n\n"
                    "<b>1️⃣ Як тебе звати, бро?</b>\n"
                    "(або як тебе кликати в чаті?)"
                ),
                parse_mode="HTML"
            )
            sent = True
        
        elif block_num == "7":
            # Блок 7: Соціальний доказ
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Я встигаю?", callback_data="yamato_am_i_in_time")],
                [InlineKeyboardButton(text="Дайте доступ", callback_data="yamato_give_access")]
            ])
            await bot.send_message(
                target_user,
                (
                    "<b>Ну шо, бро, коротко по фактах</b> 👇\n\n"
                    "<b>Yamato</b> зараз відкрив <b>першу хвилю доступу</b> — і місць лишилось не так уже й багато.\n\n"
                    "Хлопці та дівчата, що залетіли першими, вже:\n"
                    "[OK] <b>Підняли профіт</b> і спокійно торгують без паніки\n\n"
                    "<b>Ми не беремо всіх підряд</b> — тільки тих, хто <b>реально хоче діяти</b>.\n\n"
                    "Якщо відчуваєш, що пора нарешті вийти з кола зливів — <b>час діяти</b>."
                ),
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            sent = True
        
        elif block_num == "8":
            # Блок 8: Конверсія/Оплата
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="[PAYMENT] Оплатити підписку", callback_data="yamato_proceed_to_payment")]
            ])
            await bot.send_message(
                target_user,
                (
                    "<b>Окей, без мінеральної водички.</b>\n\n"
                    "<b>Yamato</b> — це закрите крипто-ком'юніті, де:\n"
                    "💎 новачки <b>не губляться</b>,\n"
                    "[STATS] трейдери <b>діляться альфою</b>,\n"
                    "💬 ніхто не впарює \"поради\" за донати.\n\n"
                    "[SECURITY] <b>Підписка: $199 на 2 місяці.</b>\n"
                    "Оплата — <b>крипта</b> або <b>картка</b>.\n\n"
                    "Після цього отримаєш доступ до Notion-бази з усіма гайдами, кейсами, апдейтами, діскордом і закритим Telegram-каналом.\n\n"
                    "<b>Ну шо, летимо?</b> [START]"
                ),
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            sent = True
        
        elif block_num == "9":
            # Блок 9: Онбординг
            await send_onboarding(bot, target_user, "https://notion.so/yamato-start")
            sent = True
        
        else:
            await callback.answer(f"[WARNING] Блок {block_num} ще не реалізований", show_alert=True)
            return
        
        if sent:
            await callback.answer(f"[OK] Блок {block_num} відправлено!", show_alert=True)
            await callback.message.answer(
                f"[OK] <b>Блок {block_num} надіслано</b>\n"
                f"[USER] Користувач: <code>{target_user}</code>",
                parse_mode="HTML"
            )
        
        await state.clear()
        
    except Exception as e:
        logger.error(f"Помилка надсилання блоку: {e}")
        await callback.answer(f"[ERROR] Помилка: {e}", show_alert=True)


# ==================== ІНФО ПРО КОРИСТУВАЧА ====================
@admin_router.callback_query(F.data == "admin_user_info")
async def user_info_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    await callback.message.answer(
        "[STATS] <b>Інфо про користувача</b>\n\n"
        "Надішліть Telegram ID:",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.info_user_id)
@admin_router.message(AdminStates.info_user_id)
async def user_info_show(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    try:
        user_id = int(message.text.strip())
        # Subscription status
        sub = await rq.menu_subscribe(user_id)
        name_email = await rq.get_email_name_to_id(user_id)
        name = name_email[0] if name_email else "—"
        email = name_email[1] if name_email else "—"
        status = "—"
        tg_link = ""
        disc_link = ""
        expires = "—"
        if sub:
            if sub["type"]:
                status = "Активна"
                tg_link = sub["text"][0] if sub["text"] else ""
                disc_link = sub["text"][1] if len(sub["text"])>1 else ""
                d = await rq.user_get_exptime(user_id)
                if d:
                    expires = d.strftime('%d.%m.%Y %H:%M')
            else:
                status = "Неактивна"
        stats_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back")]
        ])
        await message.answer(
            (
                f"[USER] <b>Користувач</b>: <code>{user_id}</code>\n"
                f"📛 Ім'я: {name}\n"
                f"📧 Email: {email}\n\n"
                f"🎟️ Статус підписки: <b>{status}</b>\n"
                f"⏰ Діє до: {expires}\n\n"
                f"🔗 TG: {tg_link or '—'}\n"
                f"🧩 Discord: {disc_link or '—'}\n"
            ),
            parse_mode="HTML",
            reply_markup=stats_kb
        )
        await state.clear()
    except ValueError:
        await message.answer("[ERROR] Некоректний ID. Спробуйте ще раз:")



# ==================== СКИНУТИ ВОРОНКУ ====================
@admin_router.callback_query(F.data == "admin_reset_funnel")
async def reset_funnel_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    await callback.message.answer(
        "[SYNC] <b>Скинути воронку</b>\n\n"
        "Надішліть Telegram ID користувача:",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.reset_user_id)


@admin_router.message(AdminStates.reset_user_id)
async def reset_funnel_execute(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    try:
        user_id = int(message.text.strip())
        # Cancel scheduled blocks in DB and reset in-memory state
        try:
            await FunnelStorage.cancel_all_blocks(user_id)
        except Exception as e:
            logger.warning(f"Cancel all blocks failed for {user_id}: {e}")
        funnel_data.pop(user_id, None)
        await message.answer(
            f"[SYNC] Воронку для користувача <code>{user_id}</code> скинуто. Почне заново при наступній взаємодії.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back")]])
        )
        await state.clear()
    except ValueError:
        await message.answer("[ERROR] Некоректний ID. Спробуйте ще раз:")


# ==================== СТАТИСТИКА ====================
@admin_router.callback_query(F.data == "admin_stats")
async def show_stats(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    # Статистика воронки (in-memory)
    total_users = len(funnel_data)
    completed = sum(1 for u in funnel_data.values() if u.get("funnel_completed"))
    in_survey = sum(1 for u in funnel_data.values() if u.get("survey_started"))

    # Статистика оплат з БД
    active_total = await rq.get_userspayed_count()
    today_new = await rq.get_userspayed_today()
    week_new = await rq.get_userspayed_countweek()
    reg_today = await rq.get_reg_today()
    reg_all = await rq.get_reg_alltime()

    stats_text = (
        "[STATS] <b>Статистика Yamato</b>\n\n"
        "<b>Воронка</b>\n"
        f"👥 Всього у воронці: {total_users}\n"
        f"[OK] Завершили: {completed}\n"
        f"📝 В анкеті: {in_survey}\n"
        f"[SYNC] У процесі: {max(total_users - completed, 0)}\n\n"
        "<b>Платежі</b>\n"
        f"🎟️ Активних підписок: {active_total or 0}\n"
        f"➕ Нові сьогодні: {today_new or 0}\n"
        f"📈 Нові за 7 днів: {week_new or 0}\n\n"
        "<b>Реєстрації</b>\n"
        f"🆕 Сьогодні: {reg_today or 0}\n"
        f"📦 Всього: {reg_all or 0}"
    )

    kb_back = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back")]])
    await callback.message.answer(stats_text, parse_mode="HTML", reply_markup=kb_back)


# ==================== СКАСУВАТИ ====================
@admin_router.callback_query(F.data == "admin_cancel")
async def admin_cancel(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    await callback.message.answer("[ERROR] Дію скасовано")
