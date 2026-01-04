"""
АДМІН-ПАНЕЛЬ YAMATO v2.0
Modern, intuitive Адмін interface with professional UX/UI
"""

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import database.requests as rq
from app.util import load_settings
from app.yamato_funnel import funnel_data, send_onboarding
from database.funnel_storage import FunnelStorage

logger = logging.getLogger(__name__)

admin_router = Router()

# Load admins
settings = load_settings()
ADMIN_IDS = settings.get("admin_id", [])

# FSM States
class AdminStates(StatesGroup):
    # УПРАВЛІННЯ КОРИСТУВАЧАМИ
    grant_access_user_id = State()
    grant_access_days = State()
    grant_access_confirm = State()
    
    # Блок sending
    send_block_user_id = State()
    send_block_select = State()
    
    # Користувач Пошук
    search_query = State()
    
    # Розсилка
    broadcast_message = State()
    broadcast_confirm = State()
    
    # Edit ПІДПИСКА
    edit_sub_user_id = State()
    edit_sub_days = State()


def is_admin(user_id: int) -> bool:
    """Check if Користувач is Адмін"""
    return user_id in ADMIN_IDS


def create_back_button(callback_data: str = "admin_main") -> List[List[InlineKeyboardButton]]:
    """Create standard Назад button"""
    return [[InlineKeyboardButton(text="⬅️ Назад", callback_data=callback_data)]]


# ==================== Головна DASHBOARD ====================
@admin_router.message(Command("Адмін"))
async def admin_dashboard(message: Message, state: FSMContext):
    """Головна Адмін dashboard with live Статистика"""
    user_id = message.from_user.id
    
    if not is_admin(user_id):
        await message.answer("❌ У вас немає доступу до адмін-панелі.")
        return
    
    await state.clear()
    
    # Get live statistics
    try:
        active_subs = await rq.get_userspayed_count() or 0
        today_new = await rq.get_userspayed_today() or 0
        week_new = await rq.get_userspayed_countweek() or 0
        reg_today = await rq.get_reg_today() or 0
        reg_all = await rq.get_reg_alltime() or 0
        
        # Funnel Статистика
        funnel_users = len(funnel_data)
        Завершено = sum(1 for u in funnel_data.values() if u.get("funnel_completed"))
        
        stats_text = (
            "📊 <b>АДМІН-ПАНЕЛЬ YAMATO</b>\n"
            f"ℹ️ Адмін: {message.from_user.full_name}\n"
            f"📈 Час: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
            
            "<b>📈 Live Статистика:</b>\n"
            f"👤 Активних підписок: <b>{active_subs}</b>\n"
            f"✅ Нових сьогодні: <b>{today_new}</b>\n"
            f"🔄 Нових за тиждень: <b>{week_new}</b>\n"
            f"🚀 Реєстрацій сьогодні: <b>{reg_today}</b>\n"
            f"💾 Всього користувачів: <b>{reg_all}</b>\n\n"
            
            f"<b>📮 СТАТУС ВОРОНКИ:</b>\n"
            f"ℹ️ У воронці: <b>{funnel_users}</b>\n"
            f"✅ Завершено: <b>{Завершено}</b>\n"
            f"🔄 В процесі: <b>{max(funnel_users - Завершено, 0)}</b>"
        )
    except Exception as e:
        logger.Помилка(f"Помилка loading Статистика: {e}")
        stats_text = "❌ <b>Помилка завантаження статистики</b>"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="👤 Користувачі", callback_data="admin_users_menu"),
            InlineKeyboardButton(text="📈 Статистика", callback_data="admin_stats_detailed")
        ],
        [
            InlineKeyboardButton(text="💳 Видати доступ", callback_data="admin_grant_access"),
            InlineKeyboardButton(text="📮 Надіслати блок", callback_data="admin_send_block")
        ],
        [
            InlineKeyboardButton(text="🔍 Пошук користувача", callback_data="admin_search_user"),
            InlineKeyboardButton(text="📢 Розсилка", callback_data="admin_broadcast")
        ],
        [
            InlineKeyboardButton(text="🔄 Оновити Статистика", callback_data="admin_refresh_dashboard")
        ]
    ])
    
    await message.answer(stats_text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.callback_query(F.data == "admin_main")
async def admin_main_callback(callback: CallbackQuery, state: FSMContext):
    """Return to Головна dashboard from callback"""
    await callback.answer()
    await state.clear()
    await admin_dashboard(callback.message, state)


@admin_router.callback_query(F.data == "admin_refresh_dashboard")
async def admin_refresh_dashboard(callback: CallbackQuery):
    """Оновити dashboard Статистика"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer("🔄 Refreshing...", show_alert=False)
    
    # Reload Статистика
    try:
        active_subs = await rq.get_userspayed_count() or 0
        today_new = await rq.get_userspayed_today() or 0
        week_new = await rq.get_userspayed_countweek() or 0
        reg_today = await rq.get_reg_today() or 0
        reg_all = await rq.get_reg_alltime() or 0
        
        funnel_users = len(funnel_data)
        Завершено = sum(1 for u in funnel_data.values() if u.get("funnel_completed"))
        
        stats_text = (
            "📊 <b>АДМІН-ПАНЕЛЬ YAMATO</b>\n"
            f"ℹ️ Адмін: {callback.from_user.full_name}\n"
            f"📈 Час: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
            
            "<b>📈 Live Статистика:</b>\n"
            f"👤 Активних підписок: <b>{active_subs}</b>\n"
            f"✅ Нових сьогодні: <b>{today_new}</b>\n"
            f"🔄 Нових за тиждень: <b>{week_new}</b>\n"
            f"🚀 Реєстрацій сьогодні: <b>{reg_today}</b>\n"
            f"💾 Всього користувачів: <b>{reg_all}</b>\n\n"
            
            f"<b>📮 СТАТУС ВОРОНКИ:</b>\n"
            f"ℹ️ У воронці: <b>{funnel_users}</b>\n"
            f"✅ Завершено: <b>{Завершено}</b>\n"
            f"🔄 В процесі: <b>{max(funnel_users - Завершено, 0)}</b>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="👤 Користувачі", callback_data="admin_users_menu"),
                InlineKeyboardButton(text="📈 Статистика", callback_data="admin_stats_detailed")
            ],
            [
                InlineKeyboardButton(text="💳 Видати доступ", callback_data="admin_grant_access"),
                InlineKeyboardButton(text="📮 Надіслати блок", callback_data="admin_send_block")
            ],
            [
                InlineKeyboardButton(text="🔍 Пошук користувача", callback_data="admin_search_user"),
                InlineKeyboardButton(text="📢 Розсилка", callback_data="admin_broadcast")
            ],
            [
                InlineKeyboardButton(text="🔄 Оновити Статистика", callback_data="admin_refresh_dashboard")
            ]
        ])
        
        await callback.message.edit_text(stats_text, reply_markup=keyboard, parse_mode="HTML")
    except Exception as e:
        logger.Помилка(f"Помилка refreshing dashboard: {e}")
        await callback.answer("❌ Failed to Оновити", show_alert=True)


# ==================== УПРАВЛІННЯ КОРИСТУВАЧАМИ ====================
@admin_router.callback_query(F.data == "admin_users_menu")
async def admin_users_menu(callback: CallbackQuery):
    """УПРАВЛІННЯ КОРИСТУВАЧАМИ Меню"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📋 All Користувачі", callback_data="admin_users_list:1"),
            InlineKeyboardButton(text="💳 Активні підписки", callback_data="admin_users_active:1")
        ],
        [
            InlineKeyboardButton(text="⚠️ Закінчуються", callback_data="admin_users_expiring:1"),
            InlineKeyboardButton(text="🆕 Recent Користувачі", callback_data="admin_users_recent:1")
        ],
        [
            InlineKeyboardButton(text="🔍 Пошук", callback_data="admin_search_user")
        ],
        [
            InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_main")
        ]
    ])
    
    text = (
        "<b>👤 УПРАВЛІННЯ КОРИСТУВАЧАМИ</b>\n\n"
        "Select action:"
    )
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


# Користувач list with pagination
PAGE_SIZE = 8

@admin_router.callback_query(F.data.startswith("admin_users_list:"))
async def admin_users_list(callback: CallbackQuery):
    """Paginated Користувач list"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    try:
        Сторінка = int(callback.data.split(":")[1])
    except:
        Сторінка = 1
    
    if Сторінка < 1:
        Сторінка = 1
    
    Всього = await rq.get_users_count()
    pages = max((Всього + PAGE_SIZE - 1) // PAGE_SIZE, 1)
    
    if Сторінка > pages:
        Сторінка = pages
    
    Користувачі = await rq.get_users_page(Сторінка, PAGE_SIZE)
    
    text = (
        f"<b>📋 ALL Користувачі</b>\n"
        f"ℹ️ Сторінка {Сторінка}/{pages} • Всього: {Всього}\n\n"
    )
    
    keyboard_rows = []
    
    for Користувач in Користувачі:
        Ім'я = Користувач.get("Ім'я") or "Невідомо"
        tg_id = Користувач["tg_id"]
        
        # Get ПІДПИСКА status
        sub = await rq.menu_subscribe(tg_id)
        status_icon = "✅" if sub and sub.get("type") else "❌"
        
        button_text = f"{status_icon} {Ім'я[:15]} • {tg_id}"
        keyboard_rows.append([
            InlineKeyboardButton(text=button_text, callback_data=f"admin_user_details:{tg_id}:{Сторінка}")
        ])
    
    # Navigation
    nav_buttons = []
    if Сторінка > 1:
        nav_buttons.append(InlineKeyboardButton(text="⬅️", callback_data=f"admin_users_list:{Сторінка-1}"))
    nav_buttons.append(InlineKeyboardButton(text=f"{Сторінка}/{pages}", callback_data="admin_noop"))
    if Сторінка < pages:
        nav_buttons.append(InlineKeyboardButton(text="➡️", callback_data=f"admin_users_list:{Сторінка+1}"))
    
    keyboard_rows.append(nav_buttons)
    keyboard_rows.append([InlineKeyboardButton(text="⬅️ Меню", callback_data="admin_users_menu")])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_rows)
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.callback_query(F.data.startswith("admin_user_details:"))
async def admin_user_details(callback: CallbackQuery):
    """Detailed КАРТКА КОРИСТУВАЧА with quick actions"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    # Get Користувач data
    name_email = await rq.get_email_name_to_id(tg_id)
    Ім'я = name_email[0] if name_email else "Невідомо"
    Email = name_email[1] if name_email else "Не вказано"
    
    # ПІДПИСКА
    sub = await rq.menu_subscribe(tg_id)
    status = "❌ Неактивна"
    Діє до = "—"
    tg_link = "—"
    disc_link = "—"
    days_left = 0
    
    if sub and sub.get("type"):
        status = "✅ Активна"
        tg_link = sub["text"][0] if sub.get("text") else "—"
        if sub.get("text") and len(sub["text"]) > 1:
            disc_link = sub["text"][1]
        
        exp_date = await rq.user_get_exptime(tg_id)
        if exp_date:
            Діє до = exp_date.strftime('%d.%m.%Y %H:%M')
            days_left = (exp_date - datetime.now()).днів
            
            if days_left < 0:
                status = "❌ Закінчилася"
            elif days_left <= 3:
                status = "⚠️ Закінчуються"
    
    # Promo code
    promo = await rq.get_promo_code_by_tg_id(tg_id)
    
    # СТАТУС ВОРОНКИ
    funnel_status = "Не розпочато"
    if tg_id in funnel_data:
        user_funnel = funnel_data[tg_id]
        if user_funnel.get("funnel_completed"):
            funnel_status = "✅ Завершено"
        elif user_funnel.get("survey_started"):
            funnel_status = "🔄 В анкеті"
        else:
            current_block = user_funnel.get("current_block", 0)
            funnel_status = f"ℹ️ Блок {current_block}/9"
    
    text = (
        f"<b>👤 КАРТКА КОРИСТУВАЧА</b>\n\n"
        f"🆔 <code>{tg_id}</code>\n"
        f"📛 {Ім'я}\n"
        f"📧 {Email}\n"
        f"🎟️ {promo or 'Немає'}\n\n"
        
        f"<b>💳 ПІДПИСКА</b>\n"
        f"{status}\n"
        f"📅 Діє до: {Діє до}\n"
        f"📈 Днів залишилось: {days_left if days_left > 0 else 'Закінчилася'}\n\n"
        
        f"<b>📮 СТАТУС ВОРОНКИ</b>\n"
        f"{funnel_status}\n\n"
        
        f"<b>🔗 ЗАПРОШЕННЯ</b>\n"
        f"💬 {tg_link}\n"
        f"🎮 {disc_link}"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="💳 Видати доступ", callback_data=f"admin_quick_grant:{tg_id}:{ref_page}"),
            InlineKeyboardButton(text="✏️ Редагувати підписку", callback_data=f"admin_edit_sub:{tg_id}:{ref_page}")
        ],
        [
            InlineKeyboardButton(text="📮 Надіслати блок", callback_data=f"admin_quick_block:{tg_id}:{ref_page}"),
            InlineKeyboardButton(text="🔄 Скинути воронку", callback_data=f"admin_quick_reset:{tg_id}:{ref_page}")
        ],
        [
            InlineKeyboardButton(text="💌 Надіслати повідомлення", callback_data=f"admin_send_msg:{tg_id}:{ref_page}")
        ],
        [
            InlineKeyboardButton(text="⬅️ Назад to List", callback_data=f"admin_users_list:{ref_page}")
        ]
    ])
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


# ==================== Видати доступ (IMPROVED) ====================
@admin_router.callback_query(F.data == "admin_grant_access")
async def grant_access_start(callback: CallbackQuery, state: FSMContext):
    """Start Видати доступ flow"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    await state.clear()
    
    text = (
        "<b>💳 Видати доступ</b>\n\n"
        "⌨️ Send Telegram ID:"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
    
    await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")
    await state.set_state(AdminStates.grant_access_user_id)


@admin_router.callback_query(F.data.startswith("admin_quick_grant:"))
async def grant_access_quick(callback: CallbackQuery, state: FSMContext):
    """Quick Видати доступ from КАРТКА КОРИСТУВАЧА"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    await state.update_data(target_user_id=tg_id, ref_page=ref_page)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="7 днів", callback_data="admin_grant_days:7"),
            InlineKeyboardButton(text="14 днів", callback_data="admin_grant_days:14")
        ],
        [
            InlineKeyboardButton(text="30 днів", callback_data="admin_grant_days:30"),
            InlineKeyboardButton(text="60 днів", callback_data="admin_grant_days:60")
        ],
        [
            InlineKeyboardButton(text="90 днів", callback_data="admin_grant_days:90"),
            InlineKeyboardButton(text="180 днів", callback_data="admin_grant_days:180")
        ],
        [
            InlineKeyboardButton(text="⌨️ Свій варіант", callback_data="admin_grant_days:Свій варіант")
        ],
        [
            InlineKeyboardButton(text="⬅️ Скасувати", callback_data=f"admin_user_details:{tg_id}:{ref_page}")
        ]
    ])
    
    text = (
        f"<b>💳 Видати доступ</b>\n\n"
        f"👤 Користувач: <code>{tg_id}</code>\n"
        f"📅 Select duration:"
    )
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.message(AdminStates.grant_access_user_id)
async def grant_access_get_user(message: Message, state: FSMContext):
    """Get Користувач ID and ask for днів"""
    if not is_admin(message.from_user.id):
        return
    
    try:
        user_id = int(message.text.strip())
        await state.update_data(target_user_id=user_id)
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="7 днів", callback_data="admin_grant_days:7"),
                InlineKeyboardButton(text="14 днів", callback_data="admin_grant_days:14")
            ],
            [
                InlineKeyboardButton(text="30 днів", callback_data="admin_grant_days:30"),
                InlineKeyboardButton(text="60 днів", callback_data="admin_grant_days:60")
            ],
            [
                InlineKeyboardButton(text="90 днів", callback_data="admin_grant_days:90"),
                InlineKeyboardButton(text="180 днів", callback_data="admin_grant_days:180")
            ],
            [
                InlineKeyboardButton(text="⌨️ Свій варіант", callback_data="admin_grant_days:Свій варіант")
            ],
            create_back_button("admin_main")[0]
        ])
        
        text = (
            f"<b>💳 Видати доступ</b>\n\n"
            f"✅ Користувач: <code>{user_id}</code>\n"
            f"📅 Select duration:"
        )
        
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
        
    except ValueError:
        await message.answer("❌ Invalid ID. Try again:")


@admin_router.callback_query(F.data.startswith("admin_grant_days:"))
async def grant_access_select_days(callback: CallbackQuery, state: FSMContext):
    """Select днів for access grant"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    days_str = callback.data.split(":")[1]
    
    if days_str == "Свій варіант":
        text = (
            "<b>💳 Видати доступ</b>\n\n"
            "⌨️ Enter Свій варіант number of днів:"
        )
        await callback.message.answer(text, parse_mode="HTML")
        await state.set_state(AdminStates.grant_access_days)
        return
    
    днів = int(days_str)
    await state.update_data(днів=днів)
    
    data = await state.get_data()
    user_id = data.get("target_user_id")
    
    # Show confirmation
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Підтвердити", callback_data="admin_grant_confirm"),
            InlineKeyboardButton(text="❌ Скасувати", callback_data="admin_main")
        ]
    ])
    
    text = (
        f"<b>⚠️ Підтвердити Видати доступ</b>\n\n"
        f"👤 Користувач: <code>{user_id}</code>\n"
        f"📅 днів: <b>{днів}</b>\n"
        f"📅 Діє до: {(datetime.now() + timedelta(днів=днів)).strftime('%d.%m.%Y')}\n\n"
        f"ℹ️ This will:\n"
        f"• • Створити Telegram запрошення\n"
        f"• • Створити Discord запрошення\n"
        f"• • Надіслати онбординг\n"
        f"• • Оновити базу даних\n\n"
        f"⚠️ Proceed?"
    )
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.message(AdminStates.grant_access_days)
async def grant_access_custom_days(message: Message, state: FSMContext):
    """Handle Свій варіант днів input"""
    if not is_admin(message.from_user.id):
        return
    
    try:
        днів = int(message.text.strip())
        
        if днів < 1 or днів > 3650:
            await message.answer("❌ днів must be between 1 and 3650. Try again:")
            return
        
        await state.update_data(днів=днів)
        
        data = await state.get_data()
        user_id = data.get("target_user_id")
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Підтвердити", callback_data="admin_grant_confirm"),
                InlineKeyboardButton(text="❌ Скасувати", callback_data="admin_main")
            ]
        ])
        
        text = (
            f"<b>⚠️ Підтвердити Видати доступ</b>\n\n"
            f"👤 Користувач: <code>{user_id}</code>\n"
            f"📅 днів: <b>{днів}</b>\n"
            f"📅 Діє до: {(datetime.now() + timedelta(днів=днів)).strftime('%d.%m.%Y')}\n\n"
            f"ℹ️ This will:\n"
            f"• • Створити Telegram запрошення\n"
            f"• • Створити Discord запрошення\n"
            f"• • Надіслати онбординг\n"
            f"• • Оновити базу даних\n\n"
            f"⚠️ Proceed?"
        )
        
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
        
    except ValueError:
        await message.answer("❌ Invalid number. Enter днів as integer:")


@admin_router.callback_query(F.data == "admin_grant_confirm")
async def grant_access_execute(callback: CallbackQuery, state: FSMContext):
    """Execute access grant"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer("🔄 Processing...")
    
    data = await state.get_data()
    target_user_id = data.get("target_user_id")
    днів = data.get("днів")
    ref_page = data.get("ref_page", 1)
    
    if not target_user_id or not днів:
        await callback.answer("❌ Відсутні дані", show_alert=True)
        return
    
    bot = callback.message.bot
    
    try:
        logger.info(f"[Адмін] Granting {днів} днів to Користувач {target_user_id}")
        
        # • Створити Telegram запрошення
        expiration = datetime.now() + timedelta(днів=днів)
        group_id = settings.get("group_id", [])[0] if settings.get("group_id") else Немає
        
        invite_link = Немає
        telegram_error = Немає
        
        if group_id:
            try:
                invite = await bot.create_chat_invite_link(
                    chat_id=group_id,
                    Ім'я=f"Користувач {target_user_id}",
                    expire_date=expiration,
                    member_limit=1
                )
                invite_link = invite.invite_link
                logger.info(f"✅ Created Telegram invite for {target_user_id}")
            except Exception as e:
                telegram_error = str(e)
                logger.Помилка(f"❌ Failed to • Створити Telegram запрошення: {e}")
        
        # Request Discord invite
        discord_requested = False
        if hasattr(bot, 'payment_listener') and bot.payment_listener:
            try:
                await bot.payment_listener.create_invite_discord(target_user_id, днів)
                discord_requested = True
                logger.info(f"✅ Discord запрошення запитано for {target_user_id}")
            except Exception as e:
                logger.Помилка(f"❌ Failed to request Discord invite: {e}")
        
        # Save to database
        await rq.add_userpayes(
            tg_id=target_user_id,
            price_plan=0,  # Manual grant
            day_plan=днів,
            tg_link=invite_link or "",
            disc_link=""  # Will be set via Redis callback
        )
        logger.info(f"✅ Saved to database for {target_user_id}")
        
        # • Надіслати онбординг
        onboarding_sent = False
        telegram_invite_sent = False
        user_blocked = False
        
        try:
            notion_url = "https://notion.so/yamato-start"
            await send_onboarding(bot, target_user_id, notion_url)
            onboarding_sent = True
            logger.info(f"✅ Онбординг надіслано to {target_user_id}")
        except Exception as e:
            error_msg = str(e)
            if "blocked" in error_msg.lower() or "not found" in error_msg.lower():
                user_blocked = True
            logger.warning(f"⚠️ Онбординг failed for {target_user_id}: {e}")
        
        # Send Telegram invite
        if invite_link:
            try:
                await bot.send_message(
                    target_user_id,
                    f"💬 <b>Telegram Group</b>\n\n"
                    f"🔗 Your invite:\n{invite_link}\n\n"
                    f"⚠️ One-Час use only",
                    parse_mode="HTML"
                )
                telegram_invite_sent = True
                logger.info(f"✅ Telegram запрошення надіслано to {target_user_id}")
            except Exception as e:
                error_msg = str(e)
                if "blocked" in error_msg.lower() or "not found" in error_msg.lower():
                    user_blocked = True
                logger.warning(f"⚠️ Telegram invite send failed for {target_user_id}: {e}")
        
        # Build report
        if user_blocked:
            status_text = (
                f"⚠️ <b>ACCESS GRANTED (WITH ISSUES)</b>\n\n"
                f"👤 Користувач: <code>{target_user_id}</code>\n"
                f"📅 днів: {днів}\n"
                f"✅ Database: Оновлено\n\n"
                
                f"<b>❌ ДОСТАВКА НЕ ВДАЛАСЯ</b>\n"
                f"ℹ️ Користувач blocked bot or hasn't started chat\n\n"
                
                f"<b>👨‍💻 Send manually:</b>\n"
                f"💬 {invite_link or 'N/A'}\n"
                f"🎮 Перевірте Discord бота\n\n"
                
                f"ℹ️ Ask Користувач to send /start to bot"
            )
        else:
            status_text = (
                f"✅ <b>ДОСТУП УСПІШНО ВИДАНО</b>\n\n"
                f"👤 Користувач: <code>{target_user_id}</code>\n"
                f"📅 днів: {днів}\n"
                f"📅 Діє до: {expiration.strftime('%d.%m.%Y')}\n\n"
                
                f"<b>📊 Actions Завершено:</b>\n"
                f"✅ Database Оновлено\n"
                f"{'✅' if onboarding_sent else '❌'} Онбординг надіслано\n"
                f"{'✅' if telegram_invite_sent else '❌'} Telegram запрошення надіслано\n"
                f"{'✅' if discord_requested else '❌'} Discord запрошення запитано\n"
            )
            
            if telegram_error:
                status_text += f"\n⚠️ Telegram: {telegram_error}"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="👤 Переглянути користувача", callback_data=f"admin_user_details:{target_user_id}:{ref_page}"),
                InlineKeyboardButton(text="⬅️ Головна", callback_data="admin_main")
            ]
        ])
        
        try:
            await callback.message.edit_text(status_text, reply_markup=keyboard, parse_mode="HTML")
        except:
            await callback.message.answer(status_text, reply_markup=keyboard, parse_mode="HTML")
        
        await state.clear()
        
    except Exception as e:
        logger.Помилка(f"❌ Critical Помилка in Видати доступ: {e}", exc_info=True)
        
        error_text = (
            f"❌ <b>FAILED TO Видати доступ</b>\n\n"
            f"👤 Користувач: <code>{target_user_id}</code>\n"
            f"❌ Помилка: <code>{str(e)}</code>\n\n"
            f"ℹ️ Перевірте логи для деталей"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
        
        try:
            await callback.message.edit_text(error_text, reply_markup=keyboard, parse_mode="HTML")
        except:
            await callback.message.answer(error_text, reply_markup=keyboard, parse_mode="HTML")
        
        await state.clear()


# ==================== Надіслати блок (IMPROVED) ====================
@admin_router.callback_query(F.data == "admin_send_block")
async def send_block_start(callback: CallbackQuery, state: FSMContext):
    """Start Надіслати блок flow"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    await state.clear()
    
    text = (
        "<b>📮 SEND FUNNEL Блок</b>\n\n"
        "⌨️ Send Telegram ID:"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
    
    await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")
    await state.set_state(AdminStates.send_block_user_id)


@admin_router.callback_query(F.data.startswith("admin_quick_block:"))
async def send_block_quick(callback: CallbackQuery, state: FSMContext):
    """Quick Надіслати блок from КАРТКА КОРИСТУВАЧА"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    await state.update_data(block_target_user=tg_id, ref_page=ref_page)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="1. Привітання", callback_data="admin_block_send:1"),
            InlineKeyboardButton(text="2. Туторіал", callback_data="admin_block_send:2")
        ],
        [
            InlineKeyboardButton(text="3. After Туторіал", callback_data="admin_block_send:3"),
            InlineKeyboardButton(text="4. Анонс", callback_data="admin_block_send:4")
        ],
        [
            InlineKeyboardButton(text="5. Емоційний", callback_data="admin_block_send:5"),
            InlineKeyboardButton(text="6. Анкета", callback_data="admin_block_send:6")
        ],
        [
            InlineKeyboardButton(text="7. Соціальний доказ", callback_data="admin_block_send:7"),
            InlineKeyboardButton(text="8. Конверсія", callback_data="admin_block_send:8")
        ],
        [
            InlineKeyboardButton(text="9. Онбординг", callback_data="admin_block_send:9")
        ],
        [
            InlineKeyboardButton(text="⬅️ Скасувати", callback_data=f"admin_user_details:{tg_id}:{ref_page}")
        ]
    ])
    
    text = (
        f"<b>📮 Надіслати блок</b>\n\n"
        f"👤 Користувач: <code>{tg_id}</code>\n"
        f"👆 Choose Блок:"
    )
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.message(AdminStates.send_block_user_id)
async def send_block_select(message: Message, state: FSMContext):
    """Select Блок to send"""
    if not is_admin(message.from_user.id):
        return
    
    try:
        user_id = int(message.text.strip())
        await state.update_data(block_target_user=user_id)
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="1. Привітання", callback_data="admin_block_send:1"),
                InlineKeyboardButton(text="2. Туторіал", callback_data="admin_block_send:2")
            ],
            [
                InlineKeyboardButton(text="3. After Туторіал", callback_data="admin_block_send:3"),
                InlineKeyboardButton(text="4. Анонс", callback_data="admin_block_send:4")
            ],
            [
                InlineKeyboardButton(text="5. Емоційний", callback_data="admin_block_send:5"),
                InlineKeyboardButton(text="6. Анкета", callback_data="admin_block_send:6")
            ],
            [
                InlineKeyboardButton(text="7. Соціальний доказ", callback_data="admin_block_send:7"),
                InlineKeyboardButton(text="8. Конверсія", callback_data="admin_block_send:8")
            ],
            [
                InlineKeyboardButton(text="9. Онбординг", callback_data="admin_block_send:9")
            ],
            create_back_button("admin_main")[0]
        ])
        
        text = (
            f"<b>📮 Надіслати блок</b>\n\n"
            f"✅ Користувач: <code>{user_id}</code>\n"
            f"👆 Choose Блок:"
        )
        
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
        
    except ValueError:
        await message.answer("❌ Invalid ID. Try again:")


@admin_router.callback_query(F.data.startswith("admin_block_send:"))
async def send_block_execute(callback: CallbackQuery, state: FSMContext):
    """Execute Блок send"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer("🔄 Sending...")
    
    data = await state.get_data()
    target_user = data.get("block_target_user")
    ref_page = data.get("ref_page", 1)
    
    if not target_user:
        await callback.answer("❌ Користувач not selected", show_alert=True)
        return
    
    block_num = int(callback.data.split(":")[1])
    bot = callback.message.bot
    
    try:
        # Import funnel blocks
        from aiogram.types import FSInputFile, URLInputFile
        from pathlib import Path
        
        MEMES_DIR = Path(__file__).parent.parent / "boronkabotTELEGRAM-Головна" / "memes"
        WELCOME_MEME = MEMES_DIR / "welcome_to_crypto.jpg"
        TUTORIAL_COVER = MEMES_DIR / "tutorial_cover.jpg"
        
        sent = False
        block_name = ""
        
        if block_num == 1:
            block_name = "Привітання"
            caption = (
                "Шо, бро, знову на інфоциганів натрапив? 😏\n"
                "Розслабся, тут без гівна.\n\n"
                "Я так само колись починав — без знань, без системи, просто вірив у меми про \"<i>туземун</i>\" 🚀\n\n"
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
                    await bot.send_photo(target_user, photo=URLInputFile("https://picsum.photos/seed/crypto-Привітання/1200/800.jpg"), caption=caption, reply_markup=keyboard, parse_mode="HTML")
                sent = True
            except:
                await bot.send_message(target_user, caption, reply_markup=keyboard, parse_mode="HTML")
                sent = True
        
        elif block_num == 2:
            block_name = "Туторіал"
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
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Давай туторіал 🎬", callback_data="yamato_get_tutorial")]
            ])
            try:
                if TUTORIAL_COVER.exists():
                    await bot.send_photo(target_user, photo=FSInputFile(TUTORIAL_COVER), caption=caption, reply_markup=keyboard, parse_mode="HTML")
                else:
                    await bot.send_photo(target_user, photo=URLInputFile("https://picsum.photos/seed/crypto-Туторіал/1200/800.jpg"), caption=caption, reply_markup=keyboard, parse_mode="HTML")
                sent = True
            except:
                await bot.send_message(target_user, caption, reply_markup=keyboard, parse_mode="HTML")
                sent = True
        
        elif block_num == 3:
            block_name = "After Туторіал"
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
        
        elif block_num == 9:
            block_name = "Онбординг"
            await send_onboarding(bot, target_user, "https://notion.so/yamato-start")
            sent = True
        
        else:
            await callback.answer(f"⚠️ Блок {block_num} ще не реалізовано", show_alert=True)
            return
        
        if sent:
            status_text = (
                f"✅ <b>Блок SENT</b>\n\n"
                f"📮 Блок: {block_num}. {block_name}\n"
                f"👤 Користувач: <code>{target_user}</code>\n"
                f"📊 Успішно доставлено"
            )
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [
                    InlineKeyboardButton(text="📮 Надіслати ще", callback_data=f"admin_quick_block:{target_user}:{ref_page}"),
                ],
                [
                    InlineKeyboardButton(text="👤 Переглянути користувача", callback_data=f"admin_user_details:{target_user}:{ref_page}"),
                    InlineKeyboardButton(text="⬅️ Головна", callback_data="admin_main")
                ]
            ])
            
            try:
                await callback.message.edit_text(status_text, reply_markup=keyboard, parse_mode="HTML")
            except:
                await callback.message.answer(status_text, reply_markup=keyboard, parse_mode="HTML")
        
        await state.clear()
        
    except Exception as e:
        logger.Помилка(f"❌ Failed to Надіслати блок: {e}", exc_info=True)
        
        error_text = (
            f"❌ <b>FAILED TO Надіслати блок</b>\n\n"
            f"👤 Користувач: <code>{target_user}</code>\n"
            f"❌ Помилка: <code>{str(e)}</code>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
        
        try:
            await callback.message.edit_text(error_text, reply_markup=keyboard, parse_mode="HTML")
        except:
            await callback.message.answer(error_text, reply_markup=keyboard, parse_mode="HTML")
        
        await state.clear()


# ==================== Пошук користувача ====================
@admin_router.callback_query(F.data == "admin_search_user")
async def search_user_start(callback: CallbackQuery, state: FSMContext):
    """Start Користувач Пошук"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    await state.clear()
    
    text = (
        "<b>🔍 Пошук користувача</b>\n\n"
        "⌨️ Enter Пошук query:\n"
        "• Telegram ID\n"
        "• Ім'я\n"
        "• Email"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_users_menu"))
    
    await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")
    await state.set_state(AdminStates.search_query)


@admin_router.message(AdminStates.search_query)
async def search_user_execute(message: Message, state: FSMContext):
    """Execute Користувач Пошук"""
    if not is_admin(message.from_user.id):
        return
    
    query = message.text.strip()
    
    # Try to Пошук by ID first
    try:
        user_id = int(query)
        name_email = await rq.get_email_name_to_id(user_id)
        
        if name_email:
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="👤 Детальніше", callback_data=f"admin_user_details:{user_id}:1")],
                create_back_button("admin_users_menu")[0]
            ])
            
            await message.answer(
                f"✅ <b>ЗНАЙДЕНО ЗА ID</b>\n\n"
                f"👤 ID: <code>{user_id}</code>\n"
                f"📛 Ім'я: {name_email[0] or 'Невідомо'}\n"
                f"📧 Email: {name_email[1] or 'Не вказано'}",
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            await state.clear()
            return
    except ValueError:
        pass
    
    # Пошук by Ім'я/Email (not implemented in current DB functions, but structure is ready)
    await message.answer(
        f"⚠️ <b>Пошук BY Ім'я/Email NOT IMPLEMENTED</b>\n\n"
        f"ℹ️ Currently only Пошук by Telegram ID is supported.\n"
        f"❓ Ваш запит: <code>{query}</code>\n\n"
        f"📝 Ім'я/Email Пошук coming soon",
        parse_mode="HTML"
    )
    await state.clear()


# ==================== STATISTICS ====================
@admin_router.callback_query(F.data == "admin_stats_detailed")
async def show_detailed_stats(callback: CallbackQuery):
    """Show ДЕТАЛЬНА СТАТИСТИКА"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    try:
        # Database Статистика
        active_subs = await rq.get_userspayed_count() or 0
        today_new = await rq.get_userspayed_today() or 0
        week_new = await rq.get_userspayed_countweek() or 0
        reg_today = await rq.get_reg_today() or 0
        reg_all = await rq.get_reg_alltime() or 0
        
        # Funnel Статистика
        funnel_users = len(funnel_data)
        Завершено = sum(1 for u in funnel_data.values() if u.get("funnel_completed"))
        in_survey = sum(1 for u in funnel_data.values() if u.get("survey_started"))
        in_progress = max(funnel_users - Завершено, 0)
        
        # Calculate Конверсія rate
        conversion_rate = (active_subs / reg_all * 100) if reg_all > 0 else 0
        
        stats_text = (
            "<b>📈 ДЕТАЛЬНА СТАТИСТИКА</b>\n\n"
            
            "<b>💳 ПІДПИСКИ</b>\n"
            f"✅ Активна: <b>{active_subs}</b>\n"
            f"🆕 Сьогодні: {today_new}\n"
            f"📅 Цього тижня: {week_new}\n\n"
            
            "<b>👤 РЕЄСТРАЦІЇ</b>\n"
            f"🆕 Сьогодні: {reg_today}\n"
            f"💾 All Час: {reg_all}\n"
            f"📈 Конверсія: <b>{conversion_rate:.1f}%</b>\n\n"
            
            "<b>📮 FUNNEL Статистика</b>\n"
            f"ℹ️ У воронці: {funnel_users}\n"
            f"✅ Завершено: {Завершено}\n"
            f"🔄 В анкеті: {in_survey}\n"
            f"⚠️ В процесі: {in_progress}\n"
            f"📈 Відсоток завершення: <b>{(Завершено/funnel_users*100) if funnel_users > 0 else 0:.1f}%</b>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="🔄 Оновити", callback_data="admin_stats_detailed")
            ],
            create_back_button("admin_main")[0]
        ])
        
        try:
            await callback.message.edit_text(stats_text, reply_markup=keyboard, parse_mode="HTML")
        except:
            await callback.message.answer(stats_text, reply_markup=keyboard, parse_mode="HTML")
    
    except Exception as e:
        logger.Помилка(f"❌ Failed to load Статистика: {e}")
        await callback.answer("❌ Не вдалося завантажити статистику", show_alert=True)


# ==================== Скинути воронку ====================
@admin_router.callback_query(F.data.startswith("admin_quick_reset:"))
async def reset_funnel_quick(callback: CallbackQuery):
    """Quick Скинути воронку from КАРТКА КОРИСТУВАЧА"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Підтвердити Reset", callback_data=f"admin_reset_confirm:{tg_id}:{ref_page}"),
            InlineKeyboardButton(text="❌ Скасувати", callback_data=f"admin_user_details:{tg_id}:{ref_page}")
        ]
    ])
    
    text = (
        f"<b>⚠️ Скинути воронку</b>\n\n"
        f"👤 Користувач: <code>{tg_id}</code>\n\n"
        f"ℹ️ This will:\n"
        f"• • Очистити прогрес воронки\n"
        f"• Скасувати scheduled blocks\n"
        f"• Reset Анкета data\n\n"
        f"⚠️ Користувач will start from beginning\n\n"
        f"Proceed?"
    )
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.callback_query(F.data.startswith("admin_reset_confirm:"))
async def reset_funnel_execute(callback: CallbackQuery):
    """Execute ВОРОНКУ СКИНУТО"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer("🔄 Resetting...")
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    try:
        # Скасувати scheduled blocks
        try:
            await FunnelStorage.cancel_all_blocks(tg_id)
        except Exception as e:
            logger.warning(f"⚠️ Скасувати blocks failed for {tg_id}: {e}")
        
        # Clear in-memory funnel data
        funnel_data.pop(tg_id, Немає)
        
        status_text = (
            f"✅ <b>ВОРОНКУ СКИНУТО</b>\n\n"
            f"👤 Користувач: <code>{tg_id}</code>\n"
            f"✅ Прогрес очищено\n"
            f"✅ Заплановані блоки скасовано\n"
            f"ℹ️ Користувач will restart on next interaction"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="👤 Переглянути користувача", callback_data=f"admin_user_details:{tg_id}:{ref_page}"),
                InlineKeyboardButton(text="⬅️ Головна", callback_data="admin_main")
            ]
        ])
        
        try:
            await callback.message.edit_text(status_text, reply_markup=keyboard, parse_mode="HTML")
        except:
            await callback.message.answer(status_text, reply_markup=keyboard, parse_mode="HTML")
        
        logger.info(f"✅ ВОРОНКУ СКИНУТО for Користувач {tg_id} by Адмін {callback.from_user.id}")
        
    except Exception as e:
        logger.Помилка(f"❌ Failed to Скинути воронку for {tg_id}: {e}")
        await callback.answer("❌ Скидання не вдалося", show_alert=True)


# ==================== NO-OP ====================
@admin_router.callback_query(F.data == "admin_noop")
async def admin_noop(callback: CallbackQuery):
    """No operation - just acknowledge"""
    await callback.answer()


# ==================== Розсилка (STUB) ====================
@admin_router.callback_query(F.data == "admin_broadcast")
async def broadcast_start(callback: CallbackQuery, state: FSMContext):
    """Розсилка message to all Користувачі (stub)"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    text = (
        "<b>📢 Розсилка MESSAGE</b>\n\n"
        "⚠️ Ця функція незабаром\n\n"
        "ℹ️ Will allow sending messages to:\n"
        "• All Користувачі\n"
        "• Активна subscribers only\n"
        "• Користувачі У воронці\n"
        "• Свій варіант filters"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")
