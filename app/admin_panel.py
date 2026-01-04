"""
YAMATO ADMIN PANEL v2.0
Modern, intuitive admin interface with professional UX/UI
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
    # User management
    grant_access_user_id = State()
    grant_access_days = State()
    grant_access_confirm = State()
    
    # Block sending
    send_block_user_id = State()
    send_block_select = State()
    
    # User search
    search_query = State()
    
    # Broadcast
    broadcast_message = State()
    broadcast_confirm = State()
    
    # Edit subscription
    edit_sub_user_id = State()
    edit_sub_days = State()


def is_admin(user_id: int) -> bool:
    """Check if user is admin"""
    return user_id in ADMIN_IDS


def create_back_button(callback_data: str = "admin_main") -> List[List[InlineKeyboardButton]]:
    """Create standard back button"""
    return [[InlineKeyboardButton(text="⬅️ Назад", callback_data=callback_data)]]


# ==================== MAIN DASHBOARD ====================
@admin_router.message(Command("admin"))
async def admin_dashboard(message: Message, state: FSMContext):
    """Main admin dashboard with live stats"""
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
        
        # Funnel stats
        funnel_users = len(funnel_data)
        completed = sum(1 for u in funnel_data.values() if u.get("funnel_completed"))
        
        stats_text = (
            "📊 <b>АДМІН-ПАНЕЛЬ YAMATO</b>\n"
            f"ℹ️ Адмін: {message.from_user.full_name}\n"
            f"📈 Час: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
            
            "<b>📈 Жива статистика:</b>\n"
            f"👤 Активних підписок: <b>{active_subs}</b>\n"
            f"✅ Нових сьогодні: <b>{today_new}</b>\n"
            f"🔄 Нових за тиждень: <b>{week_new}</b>\n"
            f"🚀 Реєстрацій сьогодні: <b>{reg_today}</b>\n"
            f"💾 Всього користувачів: <b>{reg_all}</b>\n\n"
            
            f"<b>📮 Статус воронки:</b>\n"
            f"ℹ️ У воронці: <b>{funnel_users}</b>\n"
            f"✅ Завершено: <b>{completed}</b>\n"
            f"🔄 В процесі: <b>{max(funnel_users - completed, 0)}</b>"
        )
    except Exception as e:
        logger.error(f"Error loading stats: {e}")
        stats_text = "❌ <b>Помилка завантаження статистики</b>"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="👥 Користувачі", callback_data="admin_users_menu"),
            InlineKeyboardButton(text="📈 Статистика", callback_data="admin_stats_detailed")
        ],
        [
            InlineKeyboardButton(text="💳 Видати доступ", callback_data="admin_grant_access"),
            InlineKeyboardButton(text="📮 Надіслати блок", callback_data="admin_send_block")
        ],
        [
            InlineKeyboardButton(text="🔍 Пошук", callback_data="admin_search_user"),
            InlineKeyboardButton(text="📢 Розсилка", callback_data="admin_broadcast")
        ],
        [
            InlineKeyboardButton(text="🔄 Оновити", callback_data="admin_refresh_dashboard")
        ]
    ])
    
    await message.answer(stats_text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.callback_query(F.data == "admin_main")
async def admin_main_callback(callback: CallbackQuery, state: FSMContext):
    """Return to main dashboard from callback"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    await state.clear()
    
    # Get live statistics
    try:
        active_subs = await rq.get_userspayed_count() or 0
        today_new = await rq.get_userspayed_today() or 0
        week_new = await rq.get_userspayed_countweek() or 0
        reg_today = await rq.get_reg_today() or 0
        reg_all = await rq.get_reg_alltime() or 0
        
        # Funnel stats
        funnel_users = len(funnel_data)
        completed = sum(1 for u in funnel_data.values() if u.get("funnel_completed"))
        
        stats_text = (
            "📊 <b>АДМІН-ПАНЕЛЬ YAMATO</b>\n"
            f"ℹ️ Адмін: {callback.from_user.full_name}\n"
            f"📈 Час: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
            
            "<b>📈 Жива статистика:</b>\n"
            f"👤 Активних підписок: <b>{active_subs}</b>\n"
            f"✅ Нових сьогодні: <b>{today_new}</b>\n"
            f"🔄 Нових за тиждень: <b>{week_new}</b>\n"
            f"🚀 Реєстрацій сьогодні: <b>{reg_today}</b>\n"
            f"💾 Всього користувачів: <b>{reg_all}</b>\n\n"
            
            f"<b>📮 Статус воронки:</b>\n"
            f"ℹ️ У воронці: <b>{funnel_users}</b>\n"
            f"✅ Завершено: <b>{completed}</b>\n"
            f"🔄 В процесі: <b>{max(funnel_users - completed, 0)}</b>"
        )
    except Exception as e:
        logger.error(f"Error loading stats: {e}")
        stats_text = "❌ <b>Помилка завантаження статистики</b>"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="👥 Користувачі", callback_data="admin_users_menu"),
            InlineKeyboardButton(text="📈 Статистика", callback_data="admin_stats_detailed")
        ],
        [
            InlineKeyboardButton(text="💳 Видати доступ", callback_data="admin_grant_access"),
            InlineKeyboardButton(text="📮 Надіслати блок", callback_data="admin_send_block")
        ],
        [
            InlineKeyboardButton(text="🔍 Пошук", callback_data="admin_search_user"),
            InlineKeyboardButton(text="📢 Розсилка", callback_data="admin_broadcast")
        ],
        [
            InlineKeyboardButton(text="🔄 Оновити", callback_data="admin_refresh_dashboard")
        ]
    ])
    
    try:
        await callback.message.edit_text(stats_text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(stats_text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.callback_query(F.data == "admin_refresh_dashboard")
async def admin_refresh_dashboard(callback: CallbackQuery):
    """Refresh dashboard stats"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer("🔄 Оновлення...", show_alert=False)
    
    # Reload stats
    try:
        active_subs = await rq.get_userspayed_count() or 0
        today_new = await rq.get_userspayed_today() or 0
        week_new = await rq.get_userspayed_countweek() or 0
        reg_today = await rq.get_reg_today() or 0
        reg_all = await rq.get_reg_alltime() or 0
        
        funnel_users = len(funnel_data)
        completed = sum(1 for u in funnel_data.values() if u.get("funnel_completed"))
        
        stats_text = (
            "📊 <b>АДМІН-ПАНЕЛЬ YAMATO</b>\n"
            f"ℹ️ Адмін: {callback.from_user.full_name}\n"
            f"📈 Час: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
            
            "<b>📈 Жива статистика:</b>\n"
            f"👤 Активних підписок: <b>{active_subs}</b>\n"
            f"✅ Нових сьогодні: <b>{today_new}</b>\n"
            f"🔄 Нових за тиждень: <b>{week_new}</b>\n"
            f"🚀 Реєстрацій сьогодні: <b>{reg_today}</b>\n"
            f"💾 Всього користувачів: <b>{reg_all}</b>\n\n"
            
            f"<b>📮 Статус воронки:</b>\n"
            f"ℹ️ У воронці: <b>{funnel_users}</b>\n"
            f"✅ Завершено: <b>{completed}</b>\n"
            f"🔄 В процесі: <b>{max(funnel_users - completed, 0)}</b>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="👥 Користувачі", callback_data="admin_users_menu"),
                InlineKeyboardButton(text="📈 Статистика", callback_data="admin_stats_detailed")
            ],
            [
                InlineKeyboardButton(text="💳 Видати доступ", callback_data="admin_grant_access"),
                InlineKeyboardButton(text="📮 Надіслати блок", callback_data="admin_send_block")
            ],
            [
                InlineKeyboardButton(text="🔍 Пошук", callback_data="admin_search_user"),
                InlineKeyboardButton(text="📢 Розсилка", callback_data="admin_broadcast")
            ],
            [
                InlineKeyboardButton(text="🔄 Оновити", callback_data="admin_refresh_dashboard")
            ]
        ])
        
        await callback.message.edit_text(stats_text, reply_markup=keyboard, parse_mode="HTML")
    except Exception as e:
        logger.error(f"Error refreshing dashboard: {e}")
        await callback.answer("❌ Не вдалося оновити", show_alert=True)


# ==================== USER MANAGEMENT ====================
@admin_router.callback_query(F.data == "admin_users_menu")
async def admin_users_menu(callback: CallbackQuery):
    """User management menu"""
    if not is_admin(callback.from_user.id):
        await callback.answer("[ERROR] Access denied", show_alert=True)
        return
    
    await callback.answer()
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="[LIST] All Users", callback_data="admin_users_list:1"),
            InlineKeyboardButton(text="[PAYMENT] Active Subs", callback_data="admin_users_active:1")
        ],
        [
            InlineKeyboardButton(text="[WARNING] Expiring Soon", callback_data="admin_users_expiring:1"),
            InlineKeyboardButton(text="[NEW] Recent Users", callback_data="admin_users_recent:1")
        ],
        [
            InlineKeyboardButton(text="[SEARCH] Search", callback_data="admin_search_user")
        ],
        [
            InlineKeyboardButton(text="[BACK] Back", callback_data="admin_main")
        ]
    ])
    
    text = (
        "<b>[USER] USER MANAGEMENT</b>\n\n"
        "Select action:"
    )
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


# User list with pagination
PAGE_SIZE = 8

@admin_router.callback_query(F.data.startswith("admin_users_list:"))
async def admin_users_list(callback: CallbackQuery):
    """Paginated user list"""
    if not is_admin(callback.from_user.id):
        await callback.answer("[ERROR] Access denied", show_alert=True)
        return
    
    await callback.answer()
    
    try:
        page = int(callback.data.split(":")[1])
    except:
        page = 1
    
    if page < 1:
        page = 1
    
    total = await rq.get_users_count()
    pages = max((total + PAGE_SIZE - 1) // PAGE_SIZE, 1)
    
    if page > pages:
        page = pages
    
    users = await rq.get_users_page(page, PAGE_SIZE)
    
    text = (
        f"<b>[LIST] ALL USERS</b>\n"
        f"[INFO] Page {page}/{pages} • Total: {total}\n\n"
    )
    
    keyboard_rows = []
    
    for user in users:
        name = user.get("name") or "Unknown"
        tg_id = user["tg_id"]
        
        # Get subscription status
        sub = await rq.menu_subscribe(tg_id)
        status_icon = "[OK]" if sub and sub.get("type") else "[ERROR]"
        
        button_text = f"{status_icon} {name[:15]} • {tg_id}"
        keyboard_rows.append([
            InlineKeyboardButton(text=button_text, callback_data=f"admin_user_details:{tg_id}:{page}")
        ])
    
    # Navigation
    nav_buttons = []
    if page > 1:
        nav_buttons.append(InlineKeyboardButton(text="[BACK]", callback_data=f"admin_users_list:{page-1}"))
    nav_buttons.append(InlineKeyboardButton(text=f"{page}/{pages}", callback_data="admin_noop"))
    if page < pages:
        nav_buttons.append(InlineKeyboardButton(text="[NEXT]", callback_data=f"admin_users_list:{page+1}"))
    
    keyboard_rows.append(nav_buttons)
    keyboard_rows.append([InlineKeyboardButton(text="[BACK] Menu", callback_data="admin_users_menu")])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_rows)
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.callback_query(F.data.startswith("admin_user_details:"))
async def admin_user_details(callback: CallbackQuery):
    """Detailed user card with quick actions"""
    if not is_admin(callback.from_user.id):
        await callback.answer("[ERROR] Access denied", show_alert=True)
        return
    
    await callback.answer()
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    # Get user data
    name_email = await rq.get_email_name_to_id(tg_id)
    name = name_email[0] if name_email else "Unknown"
    email = name_email[1] if name_email else "Not set"
    
    # Subscription
    sub = await rq.menu_subscribe(tg_id)
    status = "[ERROR] Inactive"
    expires = "—"
    tg_link = "—"
    disc_link = "—"
    days_left = 0
    
    if sub and sub.get("type"):
        status = "[OK] Active"
        tg_link = sub["text"][0] if sub.get("text") else "—"
        if sub.get("text") and len(sub["text"]) > 1:
            disc_link = sub["text"][1]
        
        exp_date = await rq.user_get_exptime(tg_id)
        if exp_date:
            expires = exp_date.strftime('%d.%m.%Y %H:%M')
            days_left = (exp_date - datetime.now()).days
            
            if days_left < 0:
                status = "[ERROR] Expired"
            elif days_left <= 3:
                status = "[WARNING] Expiring Soon"
    
    # Promo code
    promo = await rq.get_promo_code_by_tg_id(tg_id)
    
    # Funnel status
    funnel_status = "Not started"
    if tg_id in funnel_data:
        user_funnel = funnel_data[tg_id]
        if user_funnel.get("funnel_completed"):
            funnel_status = "[OK] Completed"
        elif user_funnel.get("survey_started"):
            funnel_status = "[SYNC] In survey"
        else:
            current_block = user_funnel.get("current_block", 0)
            funnel_status = f"[INFO] Block {current_block}/9"
    
    text = (
        f"<b>[USER] USER CARD</b>\n\n"
        f"[ID] <code>{tg_id}</code>\n"
        f"[NAME] {name}\n"
        f"[EMAIL] {email}\n"
        f"[PROMO] {promo or 'None'}\n\n"
        
        f"<b>[PAYMENT] SUBSCRIPTION</b>\n"
        f"{status}\n"
        f"[CALENDAR] Expires: {expires}\n"
        f"[STATS] Days left: {days_left if days_left > 0 else 'Expired'}\n\n"
        
        f"<b>[FUNNEL] FUNNEL STATUS</b>\n"
        f"{funnel_status}\n\n"
        
        f"<b>[LINK] INVITES</b>\n"
        f"[TG] {tg_link}\n"
        f"[DISCORD] {disc_link}"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="[PAYMENT] Grant Access", callback_data=f"admin_quick_grant:{tg_id}:{ref_page}"),
            InlineKeyboardButton(text="[EDIT] Edit Sub", callback_data=f"admin_edit_sub:{tg_id}:{ref_page}")
        ],
        [
            InlineKeyboardButton(text="[FUNNEL] Send Block", callback_data=f"admin_quick_block:{tg_id}:{ref_page}"),
            InlineKeyboardButton(text="[SYNC] Reset Funnel", callback_data=f"admin_quick_reset:{tg_id}:{ref_page}")
        ],
        [
            InlineKeyboardButton(text="[MESSAGE] Send Message", callback_data=f"admin_send_msg:{tg_id}:{ref_page}")
        ],
        [
            InlineKeyboardButton(text="[BACK] Back to List", callback_data=f"admin_users_list:{ref_page}")
        ]
    ])
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


# ==================== GRANT ACCESS (IMPROVED) ====================
@admin_router.callback_query(F.data == "admin_grant_access")
async def grant_access_start(callback: CallbackQuery, state: FSMContext):
    """Start grant access flow"""
    if not is_admin(callback.from_user.id):
        await callback.answer("[ERROR] Access denied", show_alert=True)
        return
    
    await callback.answer()
    await state.clear()
    
    text = (
        "<b>[PAYMENT] GRANT ACCESS</b>\n\n"
        "[INPUT] Send Telegram ID:"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
    
    await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")
    await state.set_state(AdminStates.grant_access_user_id)


@admin_router.callback_query(F.data.startswith("admin_quick_grant:"))
async def grant_access_quick(callback: CallbackQuery, state: FSMContext):
    """Quick grant access from user card"""
    if not is_admin(callback.from_user.id):
        await callback.answer("[ERROR] Access denied", show_alert=True)
        return
    
    await callback.answer()
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    await state.update_data(target_user_id=tg_id, ref_page=ref_page)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="7 days", callback_data="admin_grant_days:7"),
            InlineKeyboardButton(text="14 days", callback_data="admin_grant_days:14")
        ],
        [
            InlineKeyboardButton(text="30 days", callback_data="admin_grant_days:30"),
            InlineKeyboardButton(text="60 days", callback_data="admin_grant_days:60")
        ],
        [
            InlineKeyboardButton(text="90 days", callback_data="admin_grant_days:90"),
            InlineKeyboardButton(text="180 days", callback_data="admin_grant_days:180")
        ],
        [
            InlineKeyboardButton(text="[INPUT] Custom", callback_data="admin_grant_days:custom")
        ],
        [
            InlineKeyboardButton(text="[BACK] Cancel", callback_data=f"admin_user_details:{tg_id}:{ref_page}")
        ]
    ])
    
    text = (
        f"<b>[PAYMENT] GRANT ACCESS</b>\n\n"
        f"[USER] User: <code>{tg_id}</code>\n"
        f"[CALENDAR] Select duration:"
    )
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.message(AdminStates.grant_access_user_id)
async def grant_access_get_user(message: Message, state: FSMContext):
    """Get user ID and ask for days"""
    if not is_admin(message.from_user.id):
        return
    
    try:
        user_id = int(message.text.strip())
        await state.update_data(target_user_id=user_id)
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="7 days", callback_data="admin_grant_days:7"),
                InlineKeyboardButton(text="14 days", callback_data="admin_grant_days:14")
            ],
            [
                InlineKeyboardButton(text="30 days", callback_data="admin_grant_days:30"),
                InlineKeyboardButton(text="60 days", callback_data="admin_grant_days:60")
            ],
            [
                InlineKeyboardButton(text="90 days", callback_data="admin_grant_days:90"),
                InlineKeyboardButton(text="180 days", callback_data="admin_grant_days:180")
            ],
            [
                InlineKeyboardButton(text="[INPUT] Custom", callback_data="admin_grant_days:custom")
            ],
            create_back_button("admin_main")[0]
        ])
        
        text = (
            f"<b>[PAYMENT] GRANT ACCESS</b>\n\n"
            f"[OK] User: <code>{user_id}</code>\n"
            f"[CALENDAR] Select duration:"
        )
        
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
        
    except ValueError:
        await message.answer("[ERROR] Invalid ID. Try again:")


@admin_router.callback_query(F.data.startswith("admin_grant_days:"))
async def grant_access_select_days(callback: CallbackQuery, state: FSMContext):
    """Select days for access grant"""
    if not is_admin(callback.from_user.id):
        await callback.answer("[ERROR] Access denied", show_alert=True)
        return
    
    await callback.answer()
    
    days_str = callback.data.split(":")[1]
    
    if days_str == "custom":
        text = (
            "<b>[PAYMENT] GRANT ACCESS</b>\n\n"
            "[INPUT] Enter custom number of days:"
        )
        await callback.message.answer(text, parse_mode="HTML")
        await state.set_state(AdminStates.grant_access_days)
        return
    
    days = int(days_str)
    await state.update_data(days=days)
    
    data = await state.get_data()
    user_id = data.get("target_user_id")
    
    # Show confirmation
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="[OK] Confirm", callback_data="admin_grant_confirm"),
            InlineKeyboardButton(text="[ERROR] Cancel", callback_data="admin_main")
        ]
    ])
    
    text = (
        f"<b>[WARNING] CONFIRM GRANT ACCESS</b>\n\n"
        f"[USER] User: <code>{user_id}</code>\n"
        f"[CALENDAR] Days: <b>{days}</b>\n"
        f"[CALENDAR] Expires: {(datetime.now() + timedelta(days=days)).strftime('%d.%m.%Y')}\n\n"
        f"[INFO] This will:\n"
        f"• Create Telegram invite\n"
        f"• Create Discord invite\n"
        f"• Send onboarding\n"
        f"• Update database\n\n"
        f"[WARNING] Proceed?"
    )
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.message(AdminStates.grant_access_days)
async def grant_access_custom_days(message: Message, state: FSMContext):
    """Handle custom days input"""
    if not is_admin(message.from_user.id):
        return
    
    try:
        days = int(message.text.strip())
        
        if days < 1 or days > 3650:
            await message.answer("[ERROR] Days must be between 1 and 3650. Try again:")
            return
        
        await state.update_data(days=days)
        
        data = await state.get_data()
        user_id = data.get("target_user_id")
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="[OK] Confirm", callback_data="admin_grant_confirm"),
                InlineKeyboardButton(text="[ERROR] Cancel", callback_data="admin_main")
            ]
        ])
        
        text = (
            f"<b>[WARNING] CONFIRM GRANT ACCESS</b>\n\n"
            f"[USER] User: <code>{user_id}</code>\n"
            f"[CALENDAR] Days: <b>{days}</b>\n"
            f"[CALENDAR] Expires: {(datetime.now() + timedelta(days=days)).strftime('%d.%m.%Y')}\n\n"
            f"[INFO] This will:\n"
            f"• Create Telegram invite\n"
            f"• Create Discord invite\n"
            f"• Send onboarding\n"
            f"• Update database\n\n"
            f"[WARNING] Proceed?"
        )
        
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
        
    except ValueError:
        await message.answer("[ERROR] Invalid number. Enter days as integer:")


@admin_router.callback_query(F.data == "admin_grant_confirm")
async def grant_access_execute(callback: CallbackQuery, state: FSMContext):
    """Execute access grant"""
    if not is_admin(callback.from_user.id):
        await callback.answer("[ERROR] Access denied", show_alert=True)
        return
    
    await callback.answer("[SYNC] Processing...")
    
    data = await state.get_data()
    target_user_id = data.get("target_user_id")
    days = data.get("days")
    ref_page = data.get("ref_page", 1)
    
    if not target_user_id or not days:
        await callback.answer("[ERROR] Missing data", show_alert=True)
        return
    
    bot = callback.message.bot
    
    try:
        logger.info(f"[ADMIN] Granting {days} days to user {target_user_id}")
        
        # Create Telegram invite
        expiration = datetime.now() + timedelta(days=days)
        group_id = settings.get("group_id", [])[0] if settings.get("group_id") else None
        
        invite_link = None
        telegram_error = None
        
        if group_id:
            try:
                invite = await bot.create_chat_invite_link(
                    chat_id=group_id,
                    name=f"User {target_user_id}",
                    expire_date=expiration,
                    member_limit=1
                )
                invite_link = invite.invite_link
                logger.info(f"[OK] Created Telegram invite for {target_user_id}")
            except Exception as e:
                telegram_error = str(e)
                logger.error(f"[ERROR] Failed to create Telegram invite: {e}")
        
        # Request Discord invite
        discord_requested = False
        if hasattr(bot, 'payment_listener') and bot.payment_listener:
            try:
                await bot.payment_listener.create_invite_discord(target_user_id, days)
                discord_requested = True
                logger.info(f"[OK] Discord invite requested for {target_user_id}")
            except Exception as e:
                logger.error(f"[ERROR] Failed to request Discord invite: {e}")
        
        # Save to database
        await rq.add_userpayes(
            tg_id=target_user_id,
            price_plan=0,  # Manual grant
            day_plan=days,
            tg_link=invite_link or "",
            disc_link=""  # Will be set via Redis callback
        )
        logger.info(f"[OK] Saved to database for {target_user_id}")
        
        # Send onboarding
        onboarding_sent = False
        telegram_invite_sent = False
        user_blocked = False
        
        try:
            notion_url = "https://notion.so/yamato-start"
            await send_onboarding(bot, target_user_id, notion_url)
            onboarding_sent = True
            logger.info(f"[OK] Onboarding sent to {target_user_id}")
        except Exception as e:
            error_msg = str(e)
            if "blocked" in error_msg.lower() or "not found" in error_msg.lower():
                user_blocked = True
            logger.warning(f"[WARNING] Onboarding failed for {target_user_id}: {e}")
        
        # Send Telegram invite
        if invite_link:
            try:
                await bot.send_message(
                    target_user_id,
                    f"[TG] <b>Telegram Group</b>\n\n"
                    f"[LINK] Your invite:\n{invite_link}\n\n"
                    f"[WARNING] One-time use only",
                    parse_mode="HTML"
                )
                telegram_invite_sent = True
                logger.info(f"[OK] Telegram invite sent to {target_user_id}")
            except Exception as e:
                error_msg = str(e)
                if "blocked" in error_msg.lower() or "not found" in error_msg.lower():
                    user_blocked = True
                logger.warning(f"[WARNING] Telegram invite send failed for {target_user_id}: {e}")
        
        # Build report
        if user_blocked:
            status_text = (
                f"[WARNING] <b>ACCESS GRANTED (WITH ISSUES)</b>\n\n"
                f"[USER] User: <code>{target_user_id}</code>\n"
                f"[CALENDAR] Days: {days}\n"
                f"[OK] Database: Updated\n\n"
                
                f"<b>[ERROR] DELIVERY FAILED</b>\n"
                f"[INFO] User blocked bot or hasn't started chat\n\n"
                
                f"<b>[MANUAL] Send manually:</b>\n"
                f"[TG] {invite_link or 'N/A'}\n"
                f"[DISCORD] Check Discord bot\n\n"
                
                f"[INFO] Ask user to send /start to bot"
            )
        else:
            status_text = (
                f"[OK] <b>ACCESS GRANTED SUCCESSFULLY</b>\n\n"
                f"[USER] User: <code>{target_user_id}</code>\n"
                f"[CALENDAR] Days: {days}\n"
                f"[CALENDAR] Expires: {expiration.strftime('%d.%m.%Y')}\n\n"
                
                f"<b>[STATUS] Actions completed:</b>\n"
                f"[OK] Database updated\n"
                f"{'[OK]' if onboarding_sent else '[ERROR]'} Onboarding sent\n"
                f"{'[OK]' if telegram_invite_sent else '[ERROR]'} Telegram invite sent\n"
                f"{'[OK]' if discord_requested else '[ERROR]'} Discord invite requested\n"
            )
            
            if telegram_error:
                status_text += f"\n[WARNING] Telegram: {telegram_error}"
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="[USER] View User", callback_data=f"admin_user_details:{target_user_id}:{ref_page}"),
                InlineKeyboardButton(text="[BACK] Main", callback_data="admin_main")
            ]
        ])
        
        try:
            await callback.message.edit_text(status_text, reply_markup=keyboard, parse_mode="HTML")
        except:
            await callback.message.answer(status_text, reply_markup=keyboard, parse_mode="HTML")
        
        await state.clear()
        
    except Exception as e:
        logger.error(f"[ERROR] Critical error in grant access: {e}", exc_info=True)
        
        error_text = (
            f"[ERROR] <b>FAILED TO GRANT ACCESS</b>\n\n"
            f"[USER] User: <code>{target_user_id}</code>\n"
            f"[ERROR] Error: <code>{str(e)}</code>\n\n"
            f"[INFO] Check logs for details"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
        
        try:
            await callback.message.edit_text(error_text, reply_markup=keyboard, parse_mode="HTML")
        except:
            await callback.message.answer(error_text, reply_markup=keyboard, parse_mode="HTML")
        
        await state.clear()


# ==================== SEND BLOCK (IMPROVED) ====================
@admin_router.callback_query(F.data == "admin_send_block")
async def send_block_start(callback: CallbackQuery, state: FSMContext):
    """Start send block flow"""
    if not is_admin(callback.from_user.id):
        await callback.answer("[ERROR] Access denied", show_alert=True)
        return
    
    await callback.answer()
    await state.clear()
    
    text = (
        "<b>[FUNNEL] SEND FUNNEL BLOCK</b>\n\n"
        "[INPUT] Send Telegram ID:"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
    
    await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")
    await state.set_state(AdminStates.send_block_user_id)


@admin_router.callback_query(F.data.startswith("admin_quick_block:"))
async def send_block_quick(callback: CallbackQuery, state: FSMContext):
    """Quick send block from user card"""
    if not is_admin(callback.from_user.id):
        await callback.answer("[ERROR] Access denied", show_alert=True)
        return
    
    await callback.answer()
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    await state.update_data(block_target_user=tg_id, ref_page=ref_page)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="1. Welcome", callback_data="admin_block_send:1"),
            InlineKeyboardButton(text="2. Tutorial", callback_data="admin_block_send:2")
        ],
        [
            InlineKeyboardButton(text="3. After Tutorial", callback_data="admin_block_send:3"),
            InlineKeyboardButton(text="4. Sneak Peek", callback_data="admin_block_send:4")
        ],
        [
            InlineKeyboardButton(text="5. Emotional", callback_data="admin_block_send:5"),
            InlineKeyboardButton(text="6. Survey", callback_data="admin_block_send:6")
        ],
        [
            InlineKeyboardButton(text="7. Social Proof", callback_data="admin_block_send:7"),
            InlineKeyboardButton(text="8. Conversion", callback_data="admin_block_send:8")
        ],
        [
            InlineKeyboardButton(text="9. Onboarding", callback_data="admin_block_send:9")
        ],
        [
            InlineKeyboardButton(text="[BACK] Cancel", callback_data=f"admin_user_details:{tg_id}:{ref_page}")
        ]
    ])
    
    text = (
        f"<b>[FUNNEL] SEND BLOCK</b>\n\n"
        f"[USER] User: <code>{tg_id}</code>\n"
        f"[SELECT] Choose block:"
    )
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.message(AdminStates.send_block_user_id)
async def send_block_select(message: Message, state: FSMContext):
    """Select block to send"""
    if not is_admin(message.from_user.id):
        return
    
    try:
        user_id = int(message.text.strip())
        await state.update_data(block_target_user=user_id)
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="1. Welcome", callback_data="admin_block_send:1"),
                InlineKeyboardButton(text="2. Tutorial", callback_data="admin_block_send:2")
            ],
            [
                InlineKeyboardButton(text="3. After Tutorial", callback_data="admin_block_send:3"),
                InlineKeyboardButton(text="4. Sneak Peek", callback_data="admin_block_send:4")
            ],
            [
                InlineKeyboardButton(text="5. Emotional", callback_data="admin_block_send:5"),
                InlineKeyboardButton(text="6. Survey", callback_data="admin_block_send:6")
            ],
            [
                InlineKeyboardButton(text="7. Social Proof", callback_data="admin_block_send:7"),
                InlineKeyboardButton(text="8. Conversion", callback_data="admin_block_send:8")
            ],
            [
                InlineKeyboardButton(text="9. Onboarding", callback_data="admin_block_send:9")
            ],
            create_back_button("admin_main")[0]
        ])
        
        text = (
            f"<b>[FUNNEL] SEND BLOCK</b>\n\n"
            f"[OK] User: <code>{user_id}</code>\n"
            f"[SELECT] Choose block:"
        )
        
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
        
    except ValueError:
        await message.answer("[ERROR] Invalid ID. Try again:")


@admin_router.callback_query(F.data.startswith("admin_block_send:"))
async def send_block_execute(callback: CallbackQuery, state: FSMContext):
    """Execute block send"""
    if not is_admin(callback.from_user.id):
        await callback.answer("[ERROR] Access denied", show_alert=True)
        return
    
    await callback.answer("[SYNC] Sending...")
    
    data = await state.get_data()
    target_user = data.get("block_target_user")
    ref_page = data.get("ref_page", 1)
    
    if not target_user:
        await callback.answer("[ERROR] User not selected", show_alert=True)
        return
    
    block_num = int(callback.data.split(":")[1])
    bot = callback.message.bot
    
    try:
        # Import funnel blocks
        from aiogram.types import FSInputFile, URLInputFile
        from pathlib import Path
        
        MEMES_DIR = Path(__file__).parent.parent / "boronkabotTELEGRAM-main" / "memes"
        WELCOME_MEME = MEMES_DIR / "welcome_to_crypto.jpg"
        TUTORIAL_COVER = MEMES_DIR / "tutorial_cover.jpg"
        
        sent = False
        block_name = ""
        
        if block_num == 1:
            block_name = "Welcome"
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
        
        elif block_num == 2:
            block_name = "Tutorial"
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
        
        elif block_num == 3:
            block_name = "After Tutorial"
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
            block_name = "Onboarding"
            await send_onboarding(bot, target_user, "https://notion.so/yamato-start")
            sent = True
        
        else:
            await callback.answer(f"[WARNING] Block {block_num} not implemented yet", show_alert=True)
            return
        
        if sent:
            status_text = (
                f"[OK] <b>BLOCK SENT</b>\n\n"
                f"[FUNNEL] Block: {block_num}. {block_name}\n"
                f"[USER] User: <code>{target_user}</code>\n"
                f"[STATUS] Delivered successfully"
            )
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [
                    InlineKeyboardButton(text="[FUNNEL] Send Another", callback_data=f"admin_quick_block:{target_user}:{ref_page}"),
                ],
                [
                    InlineKeyboardButton(text="[USER] View User", callback_data=f"admin_user_details:{target_user}:{ref_page}"),
                    InlineKeyboardButton(text="[BACK] Main", callback_data="admin_main")
                ]
            ])
            
            try:
                await callback.message.edit_text(status_text, reply_markup=keyboard, parse_mode="HTML")
            except:
                await callback.message.answer(status_text, reply_markup=keyboard, parse_mode="HTML")
        
        await state.clear()
        
    except Exception as e:
        logger.error(f"[ERROR] Failed to send block: {e}", exc_info=True)
        
        error_text = (
            f"[ERROR] <b>FAILED TO SEND BLOCK</b>\n\n"
            f"[USER] User: <code>{target_user}</code>\n"
            f"[ERROR] Error: <code>{str(e)}</code>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
        
        try:
            await callback.message.edit_text(error_text, reply_markup=keyboard, parse_mode="HTML")
        except:
            await callback.message.answer(error_text, reply_markup=keyboard, parse_mode="HTML")
        
        await state.clear()


# ==================== SEARCH USER ====================
@admin_router.callback_query(F.data == "admin_search_user")
async def search_user_start(callback: CallbackQuery, state: FSMContext):
    """Start user search"""
    if not is_admin(callback.from_user.id):
        await callback.answer("[ERROR] Access denied", show_alert=True)
        return
    
    await callback.answer()
    await state.clear()
    
    text = (
        "<b>[SEARCH] SEARCH USER</b>\n\n"
        "[INPUT] Enter search query:\n"
        "• Telegram ID\n"
        "• Name\n"
        "• Email"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_users_menu"))
    
    await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")
    await state.set_state(AdminStates.search_query)


@admin_router.message(AdminStates.search_query)
async def search_user_execute(message: Message, state: FSMContext):
    """Execute user search"""
    if not is_admin(message.from_user.id):
        return
    
    query = message.text.strip()
    
    # Try to search by ID first
    try:
        user_id = int(query)
        name_email = await rq.get_email_name_to_id(user_id)
        
        if name_email:
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="[USER] View Details", callback_data=f"admin_user_details:{user_id}:1")],
                create_back_button("admin_users_menu")[0]
            ])
            
            await message.answer(
                f"[OK] <b>FOUND BY ID</b>\n\n"
                f"[USER] ID: <code>{user_id}</code>\n"
                f"[NAME] Name: {name_email[0] or 'Unknown'}\n"
                f"[EMAIL] Email: {name_email[1] or 'Not set'}",
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            await state.clear()
            return
    except ValueError:
        pass
    
    # Search by name/email (not implemented in current DB functions, but structure is ready)
    await message.answer(
        f"[WARNING] <b>SEARCH BY NAME/EMAIL NOT IMPLEMENTED</b>\n\n"
        f"[INFO] Currently only search by Telegram ID is supported.\n"
        f"[QUERY] Your query: <code>{query}</code>\n\n"
        f"[TODO] Name/email search coming soon",
        parse_mode="HTML"
    )
    await state.clear()


# ==================== STATISTICS ====================
@admin_router.callback_query(F.data == "admin_stats_detailed")
async def show_detailed_stats(callback: CallbackQuery):
    """Show detailed statistics"""
    if not is_admin(callback.from_user.id):
        await callback.answer("[ERROR] Access denied", show_alert=True)
        return
    
    await callback.answer()
    
    try:
        # Database stats
        active_subs = await rq.get_userspayed_count() or 0
        today_new = await rq.get_userspayed_today() or 0
        week_new = await rq.get_userspayed_countweek() or 0
        reg_today = await rq.get_reg_today() or 0
        reg_all = await rq.get_reg_alltime() or 0
        
        # Funnel stats
        funnel_users = len(funnel_data)
        completed = sum(1 for u in funnel_data.values() if u.get("funnel_completed"))
        in_survey = sum(1 for u in funnel_data.values() if u.get("survey_started"))
        in_progress = max(funnel_users - completed, 0)
        
        # Calculate conversion rate
        conversion_rate = (active_subs / reg_all * 100) if reg_all > 0 else 0
        
        stats_text = (
            "<b>[STATS] DETAILED STATISTICS</b>\n\n"
            
            "<b>[PAYMENT] SUBSCRIPTIONS</b>\n"
            f"[OK] Active: <b>{active_subs}</b>\n"
            f"[NEW] Today: {today_new}\n"
            f"[CALENDAR] This week: {week_new}\n\n"
            
            "<b>[USER] REGISTRATIONS</b>\n"
            f"[NEW] Today: {reg_today}\n"
            f"[DATABASE] All time: {reg_all}\n"
            f"[STATS] Conversion: <b>{conversion_rate:.1f}%</b>\n\n"
            
            "<b>[FUNNEL] FUNNEL STATS</b>\n"
            f"[INFO] In funnel: {funnel_users}\n"
            f"[OK] Completed: {completed}\n"
            f"[SYNC] In survey: {in_survey}\n"
            f"[WARNING] In progress: {in_progress}\n"
            f"[STATS] Completion rate: <b>{(completed/funnel_users*100) if funnel_users > 0 else 0:.1f}%</b>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="[SYNC] Refresh", callback_data="admin_stats_detailed")
            ],
            create_back_button("admin_main")[0]
        ])
        
        try:
            await callback.message.edit_text(stats_text, reply_markup=keyboard, parse_mode="HTML")
        except:
            await callback.message.answer(stats_text, reply_markup=keyboard, parse_mode="HTML")
    
    except Exception as e:
        logger.error(f"[ERROR] Failed to load stats: {e}")
        await callback.answer("[ERROR] Failed to load statistics", show_alert=True)


# ==================== RESET FUNNEL ====================
@admin_router.callback_query(F.data.startswith("admin_quick_reset:"))
async def reset_funnel_quick(callback: CallbackQuery):
    """Quick reset funnel from user card"""
    if not is_admin(callback.from_user.id):
        await callback.answer("[ERROR] Access denied", show_alert=True)
        return
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="[OK] Confirm Reset", callback_data=f"admin_reset_confirm:{tg_id}:{ref_page}"),
            InlineKeyboardButton(text="[ERROR] Cancel", callback_data=f"admin_user_details:{tg_id}:{ref_page}")
        ]
    ])
    
    text = (
        f"<b>[WARNING] RESET FUNNEL</b>\n\n"
        f"[USER] User: <code>{tg_id}</code>\n\n"
        f"[INFO] This will:\n"
        f"• Clear funnel progress\n"
        f"• Cancel scheduled blocks\n"
        f"• Reset survey data\n\n"
        f"[WARNING] User will start from beginning\n\n"
        f"Proceed?"
    )
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.callback_query(F.data.startswith("admin_reset_confirm:"))
async def reset_funnel_execute(callback: CallbackQuery):
    """Execute funnel reset"""
    if not is_admin(callback.from_user.id):
        await callback.answer("[ERROR] Access denied", show_alert=True)
        return
    
    await callback.answer("[SYNC] Resetting...")
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    try:
        # Cancel scheduled blocks
        try:
            await FunnelStorage.cancel_all_blocks(tg_id)
        except Exception as e:
            logger.warning(f"[WARNING] Cancel blocks failed for {tg_id}: {e}")
        
        # Clear in-memory funnel data
        funnel_data.pop(tg_id, None)
        
        status_text = (
            f"[OK] <b>FUNNEL RESET</b>\n\n"
            f"[USER] User: <code>{tg_id}</code>\n"
            f"[OK] Progress cleared\n"
            f"[OK] Scheduled blocks cancelled\n"
            f"[INFO] User will restart on next interaction"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="[USER] View User", callback_data=f"admin_user_details:{tg_id}:{ref_page}"),
                InlineKeyboardButton(text="[BACK] Main", callback_data="admin_main")
            ]
        ])
        
        try:
            await callback.message.edit_text(status_text, reply_markup=keyboard, parse_mode="HTML")
        except:
            await callback.message.answer(status_text, reply_markup=keyboard, parse_mode="HTML")
        
        logger.info(f"[OK] Funnel reset for user {tg_id} by admin {callback.from_user.id}")
        
    except Exception as e:
        logger.error(f"[ERROR] Failed to reset funnel for {tg_id}: {e}")
        await callback.answer("[ERROR] Reset failed", show_alert=True)


# ==================== NO-OP ====================
@admin_router.callback_query(F.data == "admin_noop")
async def admin_noop(callback: CallbackQuery):
    """No operation - just acknowledge"""
    await callback.answer()


# ==================== BROADCAST (STUB) ====================
@admin_router.callback_query(F.data == "admin_broadcast")
async def broadcast_start(callback: CallbackQuery, state: FSMContext):
    """Broadcast message to all users (stub)"""
    if not is_admin(callback.from_user.id):
        await callback.answer("[ERROR] Access denied", show_alert=True)
        return
    
    await callback.answer()
    
    text = (
        "<b>[BROADCAST] BROADCAST MESSAGE</b>\n\n"
        "[WARNING] This feature is coming soon\n\n"
        "[INFO] Will allow sending messages to:\n"
        "• All users\n"
        "• Active subscribers only\n"
        "• Users in funnel\n"
        "• Custom filters"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")
