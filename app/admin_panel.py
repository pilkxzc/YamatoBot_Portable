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
from typing import Optional, List, Dict, Any
import database.requests as rq
from app.util import load_settings
from app.yamato_funnel import funnel_data, send_onboarding
from database.funnel_storage import FunnelStorage
from database.models import async_session
from sqlalchemy import select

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
            InlineKeyboardButton(text="📊 Воронка аналітика", callback_data="admin_funnel_analytics")
        ],
        [
            InlineKeyboardButton(text="⏰ Нагадування підписки", callback_data="admin_subscription_reminder")
        ],
        [
            InlineKeyboardButton(text="🔄 Оновити", callback_data="admin_refresh_dashboard"),
            InlineKeyboardButton(text="🔄 Синхронізація БД", callback_data="admin_sync_databases")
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
            InlineKeyboardButton(text="📊 Воронка аналітика", callback_data="admin_funnel_analytics")
        ],
        [
            InlineKeyboardButton(text="⏰ Нагадування підписки", callback_data="admin_subscription_reminder")
        ],
        [
            InlineKeyboardButton(text="🔄 Оновити", callback_data="admin_refresh_dashboard"),
            InlineKeyboardButton(text="🔄 Синхронізація БД", callback_data="admin_sync_databases")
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
                InlineKeyboardButton(text="🔄 Оновити", callback_data="admin_refresh_dashboard"),
                InlineKeyboardButton(text="🔄 Синхронізація БД", callback_data="admin_sync_databases")
            ]
        ])
        
        await callback.message.edit_text(stats_text, reply_markup=keyboard, parse_mode="HTML")
    except Exception as e:
        logger.error(f"Error refreshing dashboard: {e}")
        await callback.answer("❌ Не вдалося оновити", show_alert=True)


@admin_router.callback_query(F.data == "admin_sync_databases")
async def admin_sync_databases(callback: CallbackQuery):
    """Manual database synchronization"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer("🔄 Синхронізація розпочата...", show_alert=False)
    
    try:
        # Import full_sync
        from database.full_sync import full_sync
        
        # Show initial status
        status = await full_sync.get_sync_status()
        
        status_text = (
            "🔄 <b>СИНХРОНІЗАЦІЯ БАЗ ДАНИХ</b>\n\n"
            f"<b>📊 Поточний стан:</b>\n"
            f"🔹 Головна БД (Main):\n"
            f"   👤 Користувачів: {status['databases']['main']['users']}\n"
            f"   💳 Підписок: {status['databases']['main']['subscriptions']}\n\n"
            f"🔹 Discord БД:\n"
            f"   👤 Користувачів: {status['databases']['discord']['users']}\n\n"
            f"🔹 Supabase (хмара):\n"
            f"   👤 Користувачів: {status['databases']['supabase']['users']}\n\n"
            f"⏱ Інтервал: {status['interval']} сек\n"
            f"▶️ Статус: {'Запущено' if status['is_running'] else 'Зупинено'}\n\n"
            "⏳ <i>Виконання синхронізації...</i>"
        )
        
        msg = await callback.message.edit_text(status_text, parse_mode="HTML")
        
        # Perform sync
        await full_sync.manual_sync()
        
        # Get updated status
        new_status = await full_sync.get_sync_status()
        
        result_text = (
            "✅ <b>СИНХРОНІЗАЦІЯ ЗАВЕРШЕНА</b>\n\n"
            f"<b>📊 Результат:</b>\n"
            f"🔹 Головна БД (Main):\n"
            f"   👤 Користувачів: {new_status['databases']['main']['users']}\n"
            f"   💳 Підписок: {new_status['databases']['main']['subscriptions']}\n\n"
            f"🔹 Discord БД:\n"
            f"   👤 Користувачів: {new_status['databases']['discord']['users']}\n\n"
            f"🔹 Supabase (хмара):\n"
            f"   👤 Користувачів: {new_status['databases']['supabase']['users']}\n\n"
            f"✅ <b>Всі бази даних синхронізовані!</b>\n"
            f"⏰ Час: {datetime.now().strftime('%H:%M:%S')}"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Синхронізувати знову", callback_data="admin_sync_databases")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_main")]
        ])
        
        await msg.edit_text(result_text, reply_markup=keyboard, parse_mode="HTML")
        
    except ImportError:
        await callback.answer("❌ Модуль синхронізації недоступний", show_alert=True)
    except Exception as e:
        logger.error(f"Sync error: {e}")
        error_text = (
            "❌ <b>ПОМИЛКА СИНХРОНІЗАЦІЇ</b>\n\n"
            f"Деталі: {str(e)}\n\n"
            "Спробуйте пізніше або зверніться до розробника."
        )
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_main")]
        ])
        try:
            await callback.message.edit_text(error_text, reply_markup=keyboard, parse_mode="HTML")
        except:
            await callback.message.answer(error_text, reply_markup=keyboard, parse_mode="HTML")


# ==================== USER MANAGEMENT ====================
@admin_router.callback_query(F.data == "admin_users_menu")
async def admin_users_menu(callback: CallbackQuery):
    """User management menu"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📋 Всі користувачі", callback_data="admin_users_list:1"),
            InlineKeyboardButton(text="💳 Активні підписки", callback_data="admin_users_active:1")
        ],
        [
            InlineKeyboardButton(text="⚠️ Закінчуються", callback_data="admin_users_expiring:1"),
            InlineKeyboardButton(text="🆕 Нові", callback_data="admin_users_recent:1")
        ],
        [
            InlineKeyboardButton(text="🔍 Пошук", callback_data="admin_search_user")
        ],
        [
            InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_main")
        ]
    ])
    
    text = (
        "<b>👥 УПРАВЛІННЯ КОРИСТУВАЧАМИ</b>\n\n"
        "Оберіть дію:"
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
        await callback.answer("❌ Доступ заборонено", show_alert=True)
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
        f"<b>📋 ВСІ КОРИСТУВАЧІ</b>\n"
        f"ℹ️ Сторінка {page}/{pages} • Всього: {total}\n\n"
    )
    
    keyboard_rows = []
    
    for user in users:
        name = user.get("name") or "Невідомо"
        tg_id = user["tg_id"]
        
        # Get subscription status
        sub = await rq.menu_subscribe(tg_id)
        status_icon = "✅" if sub and sub.get("type") else "❌"
        
        button_text = f"{status_icon} {name[:15]} • {tg_id}"
        keyboard_rows.append([
            InlineKeyboardButton(text=button_text, callback_data=f"admin_user_details:{tg_id}:{page}")
        ])
    
    # Navigation
    nav_buttons = []
    if page > 1:
        nav_buttons.append(InlineKeyboardButton(text="⬅️", callback_data=f"admin_users_list:{page-1}"))
    nav_buttons.append(InlineKeyboardButton(text=f"{page}/{pages}", callback_data="admin_noop"))
    if page < pages:
        nav_buttons.append(InlineKeyboardButton(text="➡️", callback_data=f"admin_users_list:{page+1}"))
    
    keyboard_rows.append(nav_buttons)
    keyboard_rows.append([InlineKeyboardButton(text="⬅️ Меню", callback_data="admin_users_menu")])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_rows)
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.callback_query(F.data.startswith("admin_user_details:"))
async def admin_user_details(callback: CallbackQuery):
    """Detailed user card with quick actions"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    # Get user data
    name_email = await rq.get_email_name_to_id(tg_id)
    name = name_email[0] if name_email else "Невідомо"
    email = name_email[1] if name_email else "Не вказано"
    
    # Subscription
    sub = await rq.menu_subscribe(tg_id)
    status = "❌ Неактивна"
    expires = "—"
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
            expires = exp_date.strftime('%d.%m.%Y %H:%M')
            days_left = (exp_date - datetime.now()).days
            
            if days_left < 0:
                status = "❌ Закінчилася"
            elif days_left <= 3:
                status = "⚠️ Закінчується"
    
    # Promo code
    promo = await rq.get_promo_code_by_tg_id(tg_id)
    
    # Funnel status
    funnel_status = "Не розпочато"
    if tg_id in funnel_data:
        user_funnel = funnel_data[tg_id]
        if user_funnel.get("funnel_completed"):
            funnel_status = "✅ Завершено"
        elif user_funnel.get("survey_started"):
            funnel_status = "🔄 У анкеті"
        else:
            current_block = user_funnel.get("current_block", 0)
            funnel_status = f"ℹ️ Блок {current_block}/9"
    
    text = (
        f"<b>👤 КАРТКА КОРИСТУВАЧА</b>\n\n"
        f"🆔 <code>{tg_id}</code>\n"
        f"📛 {name}\n"
        f"📧 {email}\n"
        f"🎫 {promo or 'Немає'}\n\n"
        
        f"<b>💳 ПІДПИСКА</b>\n"
        f"{status}\n"
        f"📅 Діє до: {expires}\n"
        f"📈 Днів залишилось: {days_left if days_left > 0 else 'Закінчилась'}\n\n"
        
        f"<b>📮 СТАТУС ВОРОНКИ</b>\n"
        f"{funnel_status}\n\n"
        
        f"<b>🔗 ЗАПРОШЕННЯ</b>\n"
        f"💬 {tg_link}\n"
        f"🎮 {disc_link}"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="💳 Видати доступ", callback_data=f"admin_quick_grant:{tg_id}:{ref_page}"),
            InlineKeyboardButton(text="✏️ Редагувати", callback_data=f"admin_edit_sub:{tg_id}:{ref_page}")
        ],
        [
            InlineKeyboardButton(text="📋 Результати анкети", callback_data=f"admin_view_survey:{tg_id}:{ref_page}")
        ],
        [
            InlineKeyboardButton(text="📮 Надіслати блок", callback_data=f"admin_quick_block:{tg_id}:{ref_page}"),
            InlineKeyboardButton(text="🔄 Скинути воронку", callback_data=f"admin_quick_reset:{tg_id}:{ref_page}")
        ],
        [
            InlineKeyboardButton(text="💬 Надіслати повідомлення", callback_data=f"admin_send_msg:{tg_id}:{ref_page}")
        ],
        [
            InlineKeyboardButton(text="🗑️ ВИДАЛИТИ КОРИСТУВАЧА", callback_data=f"admin_delete_user_confirm:{tg_id}:{ref_page}")
        ],
        [
            InlineKeyboardButton(text="⬅️ До списку", callback_data=f"admin_users_list:{ref_page}")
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
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    await state.clear()
    
    text = (
        "<b>💳 ВИДАЧА ДОСТУПУ</b>\n\n"
        "⌨️ Надішліть Telegram ID:"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
    
    await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")
    await state.set_state(AdminStates.grant_access_user_id)


@admin_router.callback_query(F.data.startswith("admin_quick_grant:"))
async def grant_access_quick(callback: CallbackQuery, state: FSMContext):
    """Quick grant access from user card"""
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
            InlineKeyboardButton(text="⌨️ Свій варіант", callback_data="admin_grant_days:custom")
        ],
        [
            InlineKeyboardButton(text="❌ Скасувати", callback_data=f"admin_user_details:{tg_id}:{ref_page}")
        ]
    ])
    
    text = (
        f"<b>💳 ВИДАЧА ДОСТУПУ</b>\n\n"
        f"👤 Користувач: <code>{tg_id}</code>\n"
        f"📅 Оберіть тривалість:"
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
                InlineKeyboardButton(text="⌨️ Свій варіант", callback_data="admin_grant_days:custom")
            ],
            create_back_button("admin_main")[0]
        ])
        
        text = (
            f"<b>💳 ВИДАЧА ДОСТУПУ</b>\n\n"
            f"✅ Користувач: <code>{user_id}</code>\n"
            f"📅 Оберіть тривалість:"
        )
        
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
        
    except ValueError:
        await message.answer("❌ Некоректний ID. Спробуйте ще раз:")


@admin_router.callback_query(F.data.startswith("admin_grant_days:"))
async def grant_access_select_days(callback: CallbackQuery, state: FSMContext):
    """Select days for access grant"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    days_str = callback.data.split(":")[1]
    
    if days_str == "custom":
        text = (
            "<b>💳 ВИДАЧА ДОСТУПУ</b>\n\n"
            "⌨️ Введіть кількість днів:"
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
            InlineKeyboardButton(text="✅ Підтвердити", callback_data="admin_grant_confirm"),
            InlineKeyboardButton(text="❌ Скасувати", callback_data="admin_main")
        ]
    ])
    
    text = (
        f"<b>⚠️ ПІДТВЕРДЖЕННЯ ВИДАЧІ ДОСТУПУ</b>\n\n"
        f"👤 Користувач: <code>{user_id}</code>\n"
        f"📅 Днів: <b>{days}</b>\n"
        f"📅 Діє до: {(datetime.now() + timedelta(days=days)).strftime('%d.%m.%Y')}\n\n"
        f"ℹ️ Це виконає:\n"
        f"• Створить Telegram запрошення\n"
        f"• Створить Discord запрошення\n"
        f"• Надішле онбординг\n"
        f"• Оновить базу даних\n\n"
        f"⚠️ Продовжити?"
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
            await message.answer("❌ Днів має бути від 1 до 3650. Спробуйте ще раз:")
            return
        
        await state.update_data(days=days)
        
        data = await state.get_data()
        user_id = data.get("target_user_id")
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Підтвердити", callback_data="admin_grant_confirm"),
                InlineKeyboardButton(text="❌ Скасувати", callback_data="admin_main")
            ]
        ])
        
        text = (
            f"<b>⚠️ ПІДТВЕРДЖЕННЯ ВИДАЧІ ДОСТУПУ</b>\n\n"
            f"👤 Користувач: <code>{user_id}</code>\n"
            f"📅 Днів: <b>{days}</b>\n"
            f"📅 Діє до: {(datetime.now() + timedelta(days=days)).strftime('%d.%m.%Y')}\n\n"
            f"ℹ️ Це виконає:\n"
            f"• Створить Telegram запрошення\n"
            f"• Створить Discord запрошення\n"
            f"• Надішле онбординг\n"
            f"• Оновить базу даних\n\n"
            f"⚠️ Продовжити?"
        )
        
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
        
    except ValueError:
        await message.answer("❌ Некоректне число. Введіть кількість днів:")


@admin_router.callback_query(F.data == "admin_grant_confirm")
async def grant_access_execute(callback: CallbackQuery, state: FSMContext):
    """Execute access grant"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer("🔄 Обробка...")
    
    data = await state.get_data()
    target_user_id = data.get("target_user_id")
    days = data.get("days")
    ref_page = data.get("ref_page", 1)
    
    if not target_user_id or not days:
        await callback.answer("❌ Відсутні дані", show_alert=True)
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
                logger.info(f"✅ Created Telegram invite for {target_user_id}")
            except Exception as e:
                telegram_error = str(e)
                logger.error(f"❌ Failed to create Telegram invite: {e}")
        
        # Request Discord invite
        discord_requested = False
        if hasattr(bot, 'payment_listener') and bot.payment_listener:
            try:
                await bot.payment_listener.create_invite_discord(target_user_id, days)
                discord_requested = True
                logger.info(f"✅ Discord invite requested for {target_user_id}")
            except Exception as e:
                logger.error(f"❌ Failed to request Discord invite: {e}")
        
        # Save to database
        await rq.add_userpayes(
            tg_id=target_user_id,
            price_plan=0,  # Manual grant
            day_plan=days,
            tg_link=invite_link or "",
            disc_link=""  # Will be set via Redis callback
        )
        logger.info(f"✅ Saved to database for {target_user_id}")
        
        # Send onboarding
        onboarding_sent = False
        telegram_invite_sent = False
        user_blocked = False
        
        try:
            notion_url = "https://notion.so/yamato-start"
            await send_onboarding(bot, target_user_id, notion_url)
            onboarding_sent = True
            logger.info(f"✅ Onboarding sent to {target_user_id}")
        except Exception as e:
            error_msg = str(e)
            if "blocked" in error_msg.lower() or "not found" in error_msg.lower():
                user_blocked = True
            logger.warning(f"⚠️ Onboarding failed for {target_user_id}: {e}")
        
        # Send Telegram invite
        if invite_link:
            try:
                await bot.send_message(
                    target_user_id,
                    f"[TG] <b>Telegram Group</b>\n\n"
                    f"[LINK] Your invite:\n{invite_link}\n\n"
                    f"⚠️ One-time use only",
                    parse_mode="HTML"
                )
                telegram_invite_sent = True
                logger.info(f"✅ Telegram invite sent to {target_user_id}")
            except Exception as e:
                error_msg = str(e)
                if "blocked" in error_msg.lower() or "not found" in error_msg.lower():
                    user_blocked = True
                logger.warning(f"⚠️ Telegram invite send failed for {target_user_id}: {e}")
        
        # Build report
        if user_blocked:
            status_text = (
                f"⚠️ <b>ДОСТУП ВИДАНО (ПОТРЕБУЄ РУЧНОЇ ДОСТАВКИ)</b>\n\n"
                f"👤 Користувач: <code>{target_user_id}</code>\n"
                f"📅 Днів: {days}\n"
                f"📅 Діє до: {expiration.strftime('%d.%m.%Y')}\n\n"
                
                f"✅ База даних: Оновлено\n"
                f"✅ Discord invite: Створено\n\n"
                
                f"<b>❌ АВТОМАТИЧНА ДОСТАВКА НЕ ВДАЛАСЯ</b>\n"
                f"ℹ️ Причина: Користувач не розпочав чат з ботом\n\n"
                
                f"<b>📱 ІНСТРУКЦІЯ ДЛЯ КОРИСТУВАЧА:</b>\n"
                f"1️⃣ Відкрити бота @yamatospikerbot\n"
                f"2️⃣ Натиснути кнопку START або надіслати /start\n"
                f"3️⃣ Отримати всі посилання автоматично\n\n"
                
                f"<b>👨‍💻 АБО НАДІШЛІТЬ ВРУЧНУ:</b>\n"
                f"💬 Telegram: {invite_link or 'створюється...'}\n"
                f"🎮 Discord: очікує доставки ботом\n\n"
                
                f"ℹ️ <i>Discord посилання буде надіслано автоматично після /start</i>"
            )
        else:
            status_text = (
                f"✅ <b>ДОСТУП УСПІШНО ВИДАНО</b>\n\n"
                f"👤 Користувач: <code>{target_user_id}</code>\n"
                f"📅 Днів: {days}\n"
                f"📅 Діє до: {expiration.strftime('%d.%m.%Y')}\n\n"
                
                f"<b>📊 Виконані дії:</b>\n"
                f"✅ База даних оновлена\n"
                f"{'✅' if onboarding_sent else '⏳'} Onboarding: {'надіслано' if onboarding_sent else 'очікує'}\n"
                f"{'✅' if telegram_invite_sent else '⏳'} Telegram invite: {'надіслано' if telegram_invite_sent else 'очікує'}\n"
                f"{'✅' if discord_requested else '⏳'} Discord invite: {'створюється' if discord_requested else 'очікує'}\n"
            )
            
            if telegram_error:
                status_text += f"\n⚠️ Telegram помилка: {telegram_error}"
        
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
        logger.error(f"❌ Critical error in grant access: {e}", exc_info=True)
        
        error_text = (
            f"❌ <b>НЕ ВДАЛОСЯ ВИДАТИ ДОСТУП</b>\n\n"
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


# ==================== SEND BLOCK (IMPROVED) ====================
@admin_router.callback_query(F.data == "admin_send_block")
async def send_block_start(callback: CallbackQuery, state: FSMContext):
    """Start send block flow"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    await state.clear()
    
    text = (
        "<b>📮 НАДІСЛАТИ БЛОК ВОРОНКИ</b>\n\n"
        "⌨️ Надішліть Telegram ID:"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
    
    await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")
    await state.set_state(AdminStates.send_block_user_id)


@admin_router.callback_query(F.data.startswith("admin_quick_block:"))
async def send_block_quick(callback: CallbackQuery, state: FSMContext):
    """Quick send block from user card"""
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
            InlineKeyboardButton(text="1️⃣ Привітання", callback_data="admin_block_send:1"),
            InlineKeyboardButton(text="2️⃣ Туторіал", callback_data="admin_block_send:2")
        ],
        [
            InlineKeyboardButton(text="3️⃣ Після туторіалу", callback_data="admin_block_send:3"),
            InlineKeyboardButton(text="4️⃣ Анонс", callback_data="admin_block_send:4")
        ],
        [
            InlineKeyboardButton(text="5️⃣ Емоційний", callback_data="admin_block_send:5"),
            InlineKeyboardButton(text="6️⃣ Анкета", callback_data="admin_block_send:6")
        ],
        [
            InlineKeyboardButton(text="7️⃣ Соціальний доказ", callback_data="admin_block_send:7"),
            InlineKeyboardButton(text="8️⃣ Конверсія", callback_data="admin_block_send:8")
        ],
        [
            InlineKeyboardButton(text="9️⃣ Онбординг", callback_data="admin_block_send:9")
        ],
        [
            InlineKeyboardButton(text="🔄 REENG 1", callback_data="admin_block_send:10"),
            InlineKeyboardButton(text="🔄 REENG 2A", callback_data="admin_block_send:11")
        ],
        [
            InlineKeyboardButton(text="🔄 REENG 2B", callback_data="admin_block_send:14"),
            InlineKeyboardButton(text="🔄 REENG 3", callback_data="admin_block_send:12")
        ],
        [
            InlineKeyboardButton(text="🔄 REENG 4", callback_data="admin_block_send:13")
        ],
        [
            InlineKeyboardButton(text="❌ Скасувати", callback_data=f"admin_user_details:{tg_id}:{ref_page}")
        ]
    ])
    
    text = (
        f"<b>📮 НАДІСЛАТИ БЛОК</b>\n\n"
        f"👤 User: <code>{tg_id}</code>\n"
        f"👆 Оберіть блок:"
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
                InlineKeyboardButton(text="1️⃣ Привітання", callback_data="admin_block_send:1"),
                InlineKeyboardButton(text="2️⃣ Туторіал", callback_data="admin_block_send:2")
            ],
            [
                InlineKeyboardButton(text="3️⃣ Після туторіалу", callback_data="admin_block_send:3"),
                InlineKeyboardButton(text="4️⃣ Анонс", callback_data="admin_block_send:4")
            ],
            [
                InlineKeyboardButton(text="5️⃣ Емоційний", callback_data="admin_block_send:5"),
                InlineKeyboardButton(text="6️⃣ Анкета", callback_data="admin_block_send:6")
            ],
            [
                InlineKeyboardButton(text="7️⃣ Соціальний доказ", callback_data="admin_block_send:7"),
                InlineKeyboardButton(text="8️⃣ Конверсія", callback_data="admin_block_send:8")
            ],
            [
                InlineKeyboardButton(text="9️⃣ Онбординг", callback_data="admin_block_send:9")
            ],
            [
                InlineKeyboardButton(text="🔄 REENG 1", callback_data="admin_block_send:10"),
                InlineKeyboardButton(text="🔄 REENG 2A", callback_data="admin_block_send:11")
            ],
            [
                InlineKeyboardButton(text="🔄 REENG 2B", callback_data="admin_block_send:14"),
                InlineKeyboardButton(text="🔄 REENG 3", callback_data="admin_block_send:12")
            ],
            [
                InlineKeyboardButton(text="🔄 REENG 4", callback_data="admin_block_send:13")
            ],
            create_back_button("admin_main")[0]
        ])
        
        text = (
            f"<b>📮 НАДІСЛАТИ БЛОК</b>\n\n"
            f"✅ User: <code>{user_id}</code>\n"
            f"👆 Оберіть блок:"
        )
        
        await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
        
    except ValueError:
        await message.answer("❌ Invalid ID. Try again:")


@admin_router.callback_query(F.data.startswith("admin_block_send:"))
async def send_block_execute(callback: CallbackQuery, state: FSMContext):
    """Execute block send"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer("🔄 Надсилання...")
    
    data = await state.get_data()
    target_user = data.get("block_target_user")
    ref_page = data.get("ref_page", 1)
    
    if not target_user:
        await callback.answer("❌ Користувач не вибраний", show_alert=True)
        return
    
    block_num = int(callback.data.split(":")[1])
    bot = callback.message.bot
    
    try:
        # Import funnel blocks
        from aiogram.types import FSInputFile, URLInputFile
        from pathlib import Path
        
        MEMES_DIR = Path(__file__).parent.parent / "memes"
        WELCOME_MEME = MEMES_DIR / "welcome_to_crypto.jpg"
        TUTORIAL_COVER = MEMES_DIR / "tutorial_cover.jpg"
        
        sent = False
        block_name = ""
        
        if block_num == 1:
            block_name = "Welcome"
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
                "[✅] <b>10 хвилин чистої альфи</b>\n"
                "[✅] Нічого зайвого\n"
                "[✅] Після — вже будеш <b>на голову вищим за 80% новачків</b>\n\n"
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

        elif block_num == 10:
            block_name = "Reeng 1"
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="👉 Покажи на практиці", callback_data="reeng_show_practice")],
                [InlineKeyboardButton(text="👉 Окей, зрозумів", callback_data="reeng_understood")]
            ])
            message_text = (
                "ℹ️ Бачу, тебе зацікавила спільнота Yamato.\n"
                "Маємо для тебе приємний бонус.\n\n"
                "<b>3 питання, які більшість ігнорує — і саме через це втрачає гроші:</b>\n\n"
                "1️⃣ Я реально заробляю — чи просто сподіваюсь \"швидко вистрілить\"?\n\n"
                "2️⃣ Якщо ця угода піде в мінус — я знаю, що робити, чи просто панікую?\n\n"
                "3️⃣ Я зараз дію з розумінням ринку — чи через нестачу грошей і страх втратити шанс?\n\n"
                "Якщо ці питання дратують — вони якраз про те місце, де зазвичай і зливають."
            )
            await bot.send_message(target_user, message_text, reply_markup=keyboard, parse_mode="HTML")
            sent = True

        elif block_num == 11:
            block_name = "Reeng 2"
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
            await bot.send_message(target_user, message_text, reply_markup=keyboard, parse_mode="HTML")
            sent = True

        elif block_num == 14:
            block_name = "Reeng 2B"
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
            await bot.send_message(target_user, message_text, reply_markup=keyboard, parse_mode="HTML")
            sent = True

        elif block_num == 12:
            block_name = "Reeng 3"
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="👉 Хочу зрозуміти цей підхід", callback_data="reeng_understand_approach")],
                [InlineKeyboardButton(text="👉 Я ще думаю", callback_data="reeng_still_thinking")]
            ])
            message_text = (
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
            )
            await bot.send_message(target_user, message_text, reply_markup=keyboard, parse_mode="HTML")
            sent = True

        elif block_num == 13:
            block_name = "Reeng 4"
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="👉 Зайти в Yamato", callback_data="yamato_proceed_to_payment")],
                [InlineKeyboardButton(text="👉 Залишу на потім", callback_data="reeng_later")]
            ])
            message_text = (
                "Скажу прямо.\n\n"
                "<b>Yamato — не для всіх.</b>\n\n"
                "Але якщо ти:\n"
                "— втомився жити \"від можливості до можливості\"\n"
                "— хочеш фінансової стабільності, а не разових удач\n"
                "— хочеш жити нормально, дозволяти собі базові речі,\n"
                "   а не постійно рахувати й обмежувати себе\n\n"
                "Тоді ти вже розумієш, навіщо існує Yamato.\n\n"
                "Двері відкриті. Ти знаєш, де нас знайти."
            )
            await bot.send_message(target_user, message_text, reply_markup=keyboard, parse_mode="HTML")
            sent = True

        elif block_num == 6:
            # Анкета: відправляємо CTA на старт опитування
            block_name = "Survey CTA"
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Мені це треба 🔥", callback_data="yamato_need_this")]
            ])
            message_text = (
                "Слухай, бро, скажи чесно — скільки разів уже <i>\"починав із понеділка\"</i>? 😅\n\n"
                "<b>Крипта — це не рулетка і не марафон зливів.</b>\n"
                "Просто більшість не мають нормального оточення, яке підтримає, коли все летить у мінус.\n\n"
                "Ми в <b>Yamato</b> якраз говоримо про це — ми не просто чат, а місце, де ти відчуєш справжній \"смак\" крипти і досягнеш \"дзену\".\n\n"
                "Хочеш відчути себе частиною нашого ком'юніті, де замість \"зливайся\" кажуть <b>\"тримай лінію\"</b>? 💪"
            )
            try:
                await bot.send_message(
                    target_user,
                    message_text,
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )
                sent = True
            except Exception as e:
                logger.error(f"[ADMIN] Не вдалося надіслати блок 6 користувачу {target_user}: {e}")
                try:
                    # fallback без розмітки
                    await bot.send_message(target_user, message_text)
                    sent = True
                except Exception as e2:
                    logger.error(f"[ADMIN] Fallback text send failed для {target_user}: {e2}")
                    sent = False
        
        else:
            await callback.answer(f"⚠️ Блок {block_num} ще не реалізовано", show_alert=True)
            return
        
        if sent:
            status_text = (
                f"✅ <b>БЛОК НАДІСЛАНО</b>\n\n"
                f"📮 Блок: {block_num}. {block_name}\n"
                f"👤 User: <code>{target_user}</code>\n"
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
            except Exception:
                await callback.message.answer(status_text, reply_markup=keyboard, parse_mode="HTML")
        else:
            fail_text = (
                f"❌ <b>НЕ ВДАЛОСЯ НАДІСЛАТИ</b>\n\n"
                f"📮 Блок: {block_num}\n"
                f"👤 User: <code>{target_user}</code>\n"
                f"Перевір: користувач не заблокував бота / чат існує."
            )
            try:
                await callback.message.edit_text(fail_text, parse_mode="HTML")
            except Exception:
                await callback.message.answer(fail_text, parse_mode="HTML")
        
        await state.clear()
        
    except Exception as e:
        logger.error(f"❌ Failed to send block: {e}", exc_info=True)
        
        error_text = (
            f"❌ <b>НЕ ВДАЛОСЯ НАДІСЛАТИ БЛОК</b>\n\n"
            f"👤 User: <code>{target_user}</code>\n"
            f"❌ Помилка: <code>{str(e)}</code>"
        )
        
        keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
        try:
            await callback.message.edit_text(error_text, reply_markup=keyboard, parse_mode="HTML")
        except Exception:
            await callback.message.answer(error_text, reply_markup=keyboard, parse_mode="HTML")
        
        await state.clear()


# ==================== SEARCH USER ====================
@admin_router.callback_query(F.data == "admin_search_user")
async def search_user_start(callback: CallbackQuery, state: FSMContext):
    """Start user search"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    await state.clear()
    
    text = (
        "<b>🔍 ПОШУК КОРИСТУВАЧА</b>\n\n"
        "⌨️ Введіть пошуковий запит:\n"
        "• Telegram ID\n"
        "• Ім'я\n"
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
                [InlineKeyboardButton(text="👤 View Details", callback_data=f"admin_user_details:{user_id}:1")],
                create_back_button("admin_users_menu")[0]
            ])
            
            await message.answer(
                f"✅ <b>ЗНАЙДЕНО ЗА ID</b>\n\n"
                f"👤 ID: <code>{user_id}</code>\n"
                f"📛 Ім'я: {name_email[0] or 'Unknown'}\n"
                f"📧 Email: {name_email[1] or 'Not set'}",
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            await state.clear()
            return
    except ValueError:
        pass
    
    # Search by name/email - реалізація пошуку
    from database.requests import async_session
    from database.models import User, UserPayed, UserOrder
    from sqlalchemy import select, or_
    
    try:
        async with async_session() as session:
            # Check if query is numeric for tg_id search
            try:
                numeric_query = int(query)
                has_numeric = True
            except ValueError:
                has_numeric = False
                numeric_query = None
            
            # Пошук в таблиці users
            conditions = []
            if User.user_name is not None:
                conditions.append(User.user_name.ilike(f'%{query}%'))
            if has_numeric:
                conditions.append(User.tg_id == numeric_query)
            
            stmt = select(User).where(or_(*conditions)) if conditions else select(User).limit(0)
            result = await session.execute(stmt)
            users = result.scalars().all()
            
            # Пошук в таблиці userorder (name, email)
            order_conditions = []
            if UserOrder.name is not None:
                order_conditions.append(UserOrder.name.ilike(f'%{query}%'))
            if UserOrder.email is not None:
                order_conditions.append(UserOrder.email.ilike(f'%{query}%'))
            if has_numeric:
                order_conditions.append(UserOrder.tg_id == numeric_query)
            
            stmt_order = select(UserOrder).where(or_(*order_conditions)) if order_conditions else select(UserOrder).limit(0)
            result_order = await session.execute(stmt_order)
            orders = result_order.scalars().all()
            
            # Збираємо результати
            results = {}
            
            for user in users:
                results[user.tg_id] = {
                    'tg_id': user.tg_id,
                    'name': user.user_name or 'Unknown',
                    'email': 'N/A'
                }
            
            for order in orders:
                if order.tg_id not in results:
                    results[order.tg_id] = {
                        'tg_id': order.tg_id,
                        'name': order.name or 'Unknown',
                        'email': order.email or 'N/A'
                    }
                else:
                    if order.name:
                        results[order.tg_id]['name'] = order.name
                    if order.email:
                        results[order.tg_id]['email'] = order.email
            
            if not results:
                await message.answer(
                    f"❌ <b>НІЧОГО НЕ ЗНАЙДЕНО</b>\n\n"
                    f"🔍 Запит: <code>{query}</code>\n\n"
                    f"ℹ️ Спробуйте інший пошуковий запит",
                    parse_mode="HTML"
                )
                await state.clear()
                return
            
            # Відображаємо результати
            results_list = list(results.values())
            text = f"✅ <b>ЗНАЙДЕНО: {len(results_list)}</b>\n\n"
            
            for i, user in enumerate(results_list[:10], 1):
                text += f"{i}. 👤 ID: <code>{user['tg_id']}</code>\n"
                text += f"   📛 {user['name']}\n"
                if user['email'] != 'N/A':
                    text += f"   📧 {user['email']}\n"
                text += "\n"
            
            if len(results_list) > 10:
                text += f"... та ще {len(results_list) - 10} користувачів\n"
            
            # Кнопки швидкого доступу
            keyboard_buttons = []
            for user in results_list[:5]:
                keyboard_buttons.append([
                    InlineKeyboardButton(
                        text=f"👁️ {user['name'][:20]} ({user['tg_id']})",
                        callback_data=f"admin_user_details:{user['tg_id']}:1"
                    )
                ])
            
            keyboard_buttons.append(create_back_button("admin_users_menu")[0])
            keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
            
            await message.answer(text, reply_markup=keyboard, parse_mode="HTML")
            await state.clear()
            
    except Exception as e:
        logger.error(f"Помилка пошуку: {e}")
        await message.answer(
            f"❌ <b>ПОМИЛКА ПОШУКУ</b>\n\n"
            f"⚠️ {str(e)}",
            parse_mode="HTML"
        )
        await state.clear()


# ==================== STATISTICS ====================
@admin_router.callback_query(F.data == "admin_stats_detailed")
async def show_detailed_stats(callback: CallbackQuery):
    """Show detailed statistics"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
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
            "<b>📈 ДЕТАЛЬНА СТАТИСТИКА</b>\n\n"
            
            "<b>💳 ПІДПИСКИ</b>\n"
            f"✅ Активних: <b>{active_subs}</b>\n"
            f"🆕 Сьогодні: {today_new}\n"
            f"📅 Цього тижня: {week_new}\n\n"
            
            "<b>👤 РЕЄСТРАЦІЇ</b>\n"
            f"🆕 Сьогодні: {reg_today}\n"
            f"💾 За весь час: {reg_all}\n"
            f"📈 Конверсія: <b>{conversion_rate:.1f}%</b>\n\n"
            
            "<b>📮 СТАТИСТИКА ВОРОНКИ</b>\n"
            f"ℹ️ У воронці: {funnel_users}\n"
            f"✅ Завершено: {completed}\n"
            f"🔄 В анкеті: {in_survey}\n"
            f"⚠️ В процесі: {in_progress}\n"
            f"📈 Відсоток завершення: <b>{(completed/funnel_users*100) if funnel_users > 0 else 0:.1f}%</b>"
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
        logger.error(f"❌ Failed to load stats: {e}")
        await callback.answer("❌ Не вдалося завантажити статистику", show_alert=True)


# ==================== RESET FUNNEL ====================
@admin_router.callback_query(F.data.startswith("admin_quick_reset:"))
async def reset_funnel_quick(callback: CallbackQuery):
    """Quick reset funnel from user card"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Підтвердити скидання", callback_data=f"admin_reset_confirm:{tg_id}:{ref_page}"),
            InlineKeyboardButton(text="❌ Скасувати", callback_data=f"admin_user_details:{tg_id}:{ref_page}")
        ]
    ])
    
    text = (
        f"<b>⚠️ СКИДАННЯ ВОРОНКИ</b>\n\n"
        f"👤 User: <code>{tg_id}</code>\n\n"
        f"ℹ️ Це виконає:\n"
        f"• Очистить прогрес воронки\n"
        f"• Скасує заплановані блоки\n"
        f"• Скине дані анкети\n\n"
        f"⚠️ Користувач почне спочатку\n\n"
        f"Продовжити?"
    )
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.callback_query(F.data.startswith("admin_reset_confirm:"))
async def reset_funnel_execute(callback: CallbackQuery):
    """Execute funnel reset"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer("🔄 Скидання...")
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    try:
        # Cancel scheduled blocks
        try:
            await FunnelStorage.cancel_all_blocks(tg_id)
        except Exception as e:
            logger.warning(f"⚠️ Cancel blocks failed for {tg_id}: {e}")
        
        # Clear in-memory funnel data
        funnel_data.pop(tg_id, None)
        
        status_text = (
            f"✅ <b>ВОРОНКУ СКИНУТО</b>\n\n"
            f"👤 User: <code>{tg_id}</code>\n"
            f"✅ Прогрес очищено\n"
            f"✅ Заплановані блоки скасовано\n"
            f"ℹ️ Користувач почне заново при наступній взаємодії"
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
        
        logger.info(f"✅ Funnel reset for user {tg_id} by admin {callback.from_user.id}")
        
    except Exception as e:
        logger.error(f"❌ Failed to reset funnel for {tg_id}: {e}")
        await callback.answer("❌ Скидання не вдалося", show_alert=True)


# ==================== NO-OP ====================
@admin_router.callback_query(F.data == "admin_noop")
async def admin_noop(callback: CallbackQuery):
    """No operation - just acknowledge"""
    await callback.answer()


# ==================== BROADCAST ====================
@admin_router.callback_query(F.data == "admin_broadcast")
async def broadcast_start(callback: CallbackQuery, state: FSMContext):
    """Start broadcast message"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    await state.clear()
    
    text = (
        "<b>📢 РОЗСИЛКА ПОВІДОМЛЕНЬ</b>\n\n"
        "⌨️ Введіть повідомлення для розсилки:\n\n"
        "ℹ️ Підтримується:\n"
        "• Текст з форматуванням HTML\n"
        "• Емодзі\n"
        "• Посилання\n\n"
        "⚠️ Повідомлення буде відправлено всім користувачам з активною підпискою"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")
    
    await state.set_state(AdminStates.broadcast_message)


@admin_router.message(AdminStates.broadcast_message)
async def broadcast_message_received(message: Message, state: FSMContext):
    """Receive broadcast message and ask for confirmation"""
    if not is_admin(message.from_user.id):
        return
    
    broadcast_text = message.text or message.caption or ""
    
    if not broadcast_text:
        await message.answer(
            "❌ <b>ПОМИЛКА</b>\n\n"
            "Повідомлення не може бути порожнім",
            parse_mode="HTML"
        )
        return
    
    # Зберігаємо повідомлення
    await state.update_data(broadcast_text=broadcast_text)
    
    # Підрахунок кількості отримувачів
    from database.requests import async_session
    from database.models import UserPayed
    from sqlalchemy import select
    from datetime import datetime
    
    async with async_session() as session:
        stmt = select(UserPayed).where(UserPayed.date_exp > datetime.now())
        result = await session.execute(stmt)
        active_users = result.scalars().all()
        count = len(active_users)
    
    preview_text = (
        f"<b>📢 ПОПЕРЕДНІЙ ПЕРЕГЛЯД РОЗСИЛКИ</b>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{broadcast_text}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👥 Отримувачів: <b>{count}</b> активних користувачів\n\n"
        f"❓ Підтвердити розсилку?"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Підтвердити розсилку", callback_data="admin_broadcast_confirm")],
        [InlineKeyboardButton(text="❌ Скасувати", callback_data="admin_main")]
    ])
    
    await message.answer(preview_text, reply_markup=keyboard, parse_mode="HTML")
    await state.set_state(AdminStates.broadcast_confirm)


@admin_router.callback_query(F.data == "admin_broadcast_confirm")
async def broadcast_execute(callback: CallbackQuery, state: FSMContext):
    """Execute broadcast"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    data = await state.get_data()
    broadcast_text = data.get('broadcast_text')
    
    if not broadcast_text:
        await callback.message.edit_text("❌ Помилка: повідомлення не знайдено")
        await state.clear()
        return
    
    # Отримуємо список активних користувачів
    from database.requests import async_session
    from database.models import UserPayed
    from sqlalchemy import select
    from datetime import datetime
    import asyncio
    from aiogram import Bot
    
    await callback.message.edit_text(
        "🔄 <b>РОЗСИЛКА РОЗПОЧАТА</b>\n\n"
        "⏳ Надсилаю повідомлення...",
        parse_mode="HTML"
    )
    
    async with async_session() as session:
        stmt = select(UserPayed).where(UserPayed.date_exp > datetime.now())
        result = await session.execute(stmt)
        active_users = result.scalars().all()
    
    # Надсилаємо повідомлення
    success_count = 0
    fail_count = 0
    
    bot = callback.bot
    
    for user in active_users:
        try:
            await bot.send_message(user.tg_id, broadcast_text, parse_mode="HTML")
            success_count += 1
            await asyncio.sleep(0.05)  # Затримка щоб не перевантажити API
        except Exception as e:
            logger.warning(f"Не вдалося надіслати повідомлення {user.tg_id}: {e}")
            fail_count += 1
    
    # Результат
    result_text = (
        f"✅ <b>РОЗСИЛКА ЗАВЕРШЕНА</b>\n\n"
        f"📊 Статистика:\n"
        f"• Успішно: <b>{success_count}</b>\n"
        f"• Помилки: <b>{fail_count}</b>\n"
        f"• Всього: <b>{success_count + fail_count}</b>"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
    
    await callback.message.edit_text(result_text, reply_markup=keyboard, parse_mode="HTML")
    await state.clear()
    
    logger.info(f"[ADMIN] Broadcast completed: {success_count} success, {fail_count} failed")


# ==================== SUBSCRIPTION REMINDER ====================
@admin_router.callback_query(F.data == "admin_subscription_reminder")
async def subscription_reminder(callback: CallbackQuery):
    """Send subscription expiration reminders to all active users"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    # Показуємо підтвердження
    text = (
        "<b>⏰ НАГАДУВАННЯ ПРО ПІДПИСКУ</b>\n\n"
        "📨 Розіслати всім користувачам повідомлення про залишок часу підписки?\n\n"
        "ℹ️ Повідомлення отримають тільки користувачі з активною підпискою"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Підтвердити", callback_data="admin_subscription_reminder_confirm")],
        create_back_button("admin_main")[0]
    ])
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.callback_query(F.data == "admin_subscription_reminder_confirm")
async def subscription_reminder_execute(callback: CallbackQuery):
    """Execute subscription reminder broadcast"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    # Показуємо процес
    await callback.message.edit_text(
        "<b>⏰ ВІДПРАВКА НАГАДУВАНЬ...</b>\n\n"
        "⏳ Обробка користувачів...",
        parse_mode="HTML"
    )
    
    # Отримуємо bot instance
    bot = callback.bot
    
    # Отримуємо всіх користувачів з активною підпискою
    from database.requests import async_session
    from database.models import UserPayed, User
    from sqlalchemy import select
    
    success_count = 0
    fail_count = 0
    
    try:
        async with async_session() as session:
            # Отримуємо користувачів з date_exp в майбутньому з JOIN до User
            result = await session.execute(
                select(UserPayed, User)
                .join(User, UserPayed.tg_id == User.tg_id, isouter=True)
                .where(UserPayed.date_exp > datetime.now())
            )
            users_data = result.all()
            
            logger.info(f"[ADMIN] Sending subscription reminders to {len(users_data)} users")
            
            for user_payed, user in users_data:
                try:
                    # Рахуємо залишок днів
                    days_left = (user_payed.date_exp - datetime.now()).days
                    hours_left = int((user_payed.date_exp - datetime.now()).total_seconds() / 3600)
                    
                    # Формуємо повідомлення
                    if days_left > 0:
                        time_text = f"<b>{days_left} днів</b>"
                    elif hours_left > 0:
                        time_text = f"<b>{hours_left} годин</b>"
                    else:
                        minutes_left = int((user_payed.date_exp - datetime.now()).total_seconds() / 60)
                        time_text = f"<b>{minutes_left} хвилин</b>"
                    
                    # Отримуємо ім'я користувача
                    user_name = user.user_name if user else 'користувач'
                    
                    message_text = (
                        f"⏰ <b>НАГАДУВАННЯ ПРО ПІДПИСКУ</b>\n\n"
                        f"👤 Вітаємо, <b>{user_name}</b>!\n\n"
                        f"📅 Ваша підписка закінчується через: {time_text}\n"
                        f"🕐 Дата завершення: <b>{user_payed.date_exp.strftime('%d.%m.%Y %H:%M')}</b>\n\n"
                        f"💳 Щоб продовжити підписку, натисніть /payment\n\n"
                        f"❤️ Дякуємо, що з нами!"
                    )
                    
                    # Спробуємо надіслати в основний бот (YAMATO)
                    sent_success = False
                    try:
                        await bot.send_message(
                            chat_id=user_payed.tg_id,
                            text=message_text,
                            parse_mode="HTML"
                        )
                        sent_success = True
                    except Exception as e1:
                        logger.warning(f"YAMATO бот не зміг надіслати {user_payed.tg_id}: {e1}")
                        
                        # Якщо не вдалося в YAMATO, пробуємо YamatoPAY
                        try:
                            import os
                            from aiogram import Bot as PaymentBot
                            payment_token = os.getenv("ttoken_payment")
                            
                            if payment_token:
                                payment_bot = PaymentBot(token=payment_token)
                                await payment_bot.send_message(
                                    chat_id=user_payed.tg_id,
                                    text=message_text,
                                    parse_mode="HTML"
                                )
                                await payment_bot.session.close()
                                sent_success = True
                                logger.info(f"✅ YamatoPAY надіслав нагадування {user_payed.tg_id}")
                            else:
                                logger.warning("ttoken_payment не знайдено в .env")
                        except Exception as e2:
                            logger.warning(f"YamatoPAY бот не зміг надіслати {user_payed.tg_id}: {e2}")
                    
                    if sent_success:
                        success_count += 1
                    else:
                        fail_count += 1
                    
                    await asyncio.sleep(0.05)  # Антиспам
                    
                except Exception as e:
                    logger.warning(f"Не вдалося надіслати нагадування {user_payed.tg_id}: {e}")
                    fail_count += 1
    
    except Exception as e:
        logger.error(f"Error sending subscription reminders: {e}")
        await callback.message.edit_text(
            f"❌ <b>ПОМИЛКА</b>\n\n{str(e)}",
            parse_mode="HTML"
        )
        return
    
    # Результат
    result_text = (
        f"✅ <b>НАГАДУВАННЯ ВІДПРАВЛЕНО</b>\n\n"
        f"📊 Статистика:\n"
        f"• Успішно: <b>{success_count}</b>\n"
        f"• Помилки: <b>{fail_count}</b>\n"
        f"• Всього: <b>{success_count + fail_count}</b>"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=create_back_button("admin_main"))
    
    await callback.message.edit_text(result_text, reply_markup=keyboard, parse_mode="HTML")
    
    logger.info(f"[ADMIN] Subscription reminders sent: {success_count} success, {fail_count} failed")


# ==================== РЕЗУЛЬТАТИ АНКЕТИ ====================
@admin_router.callback_query(F.data.startswith("admin_view_survey:"))
async def admin_view_survey(callback: CallbackQuery):
    """Переглянути результати анкети користувача"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    # Отримуємо результати анкети
    survey = await rq.get_funnel_survey_results(tg_id)
    
    if not survey:
        text = (
            f"<b>📋 РЕЗУЛЬТАТИ АНКЕТИ</b>\n\n"
            f"🆔 Користувач: <code>{tg_id}</code>\n\n"
            f"❌ Користувач не проходив анкету або дані відсутні"
        )
    else:
        # Мапінг значень на українські назви
        exp_map = {
            "newbie": "Новачок",
            "3_6_months": "3–6 місяців",
            "about_year": "~рік",
            "luna_ftx": "Пережив LUNA / FTX"
        }
        
        pain_map = {
            "losses": "Зливи",
            "no_system": "Безсистемність",
            "scammers": "Інфоцигани",
            "dont_know_start": "Не знаю з чого почати"
        }
        
        goal_map = {
            "less_errors": "Менше помилок",
            "stable": "Стабільності",
            "community": "Нормальне ком'юніті",
            "logic": "Логіку рішень"
        }
        
        name = survey.get("name") or "—"
        experience = exp_map.get(survey.get("experience"), survey.get("experience") or "—")
        pain = pain_map.get(survey.get("pain_points"), survey.get("pain_points") or "—")
        goal = goal_map.get(survey.get("goal"), survey.get("goal") or "—")
        
        status = "✅ Завершено" if survey.get("funnel_completed") else "🔄 В процесі"
        
        text = (
            f"<b>📋 РЕЗУЛЬТАТИ АНКЕТИ</b>\n\n"
            f"🆔 Користувач: <code>{tg_id}</code>\n"
            f"📛 Ім'я: {name}\n\n"
            
            f"<b>1️⃣ Досвід у крипті:</b>\n{experience}\n\n"
            f"<b>2️⃣ Основна біль:</b>\n{pain}\n\n"
            f"<b>3️⃣ Мета:</b>\n{goal}\n\n"
            
            f"<b>Статус:</b> {status}\n"
            f"<b>Стадія:</b> {survey.get('stage', '—')}"
        )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ До картки", callback_data=f"admin_user_details:{tg_id}:{ref_page}")]
    ])
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


# ==================== ВИДАЛЕННЯ КОРИСТУВАЧА ====================
@admin_router.callback_query(F.data.startswith("admin_delete_user_confirm:"))
async def admin_delete_user_confirm(callback: CallbackQuery):
    """Підтвердження видалення користувача"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer()
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    # Отримуємо ім'я користувача
    name_email = await rq.get_email_name_to_id(tg_id)
    name = name_email[0] if name_email else "Невідомо"
    
    text = (
        f"<b>⚠️ ПІДТВЕРДЖЕННЯ ВИДАЛЕННЯ</b>\n\n"
        f"🆔 ID: <code>{tg_id}</code>\n"
        f"📛 Ім'я: {name}\n\n"
        f"❗️ <b>УВАГА!</b> Це видалить користувача з:\n"
        f"• Таблиці користувачів (User)\n"
        f"• Таблиці підписок (UserPayed)\n"
        f"• Таблиці замовлень (UserOrder)\n"
        f"• Даних воронки (FunnelProgress)\n"
        f"• Запланованих блоків (ScheduledBlock)\n\n"
        f"<b>Дану операцію НЕМОЖЛИВО скасувати!</b>"
    )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ ТАК, ВИДАЛИТИ", callback_data=f"admin_delete_user_execute:{tg_id}:{ref_page}"),
            InlineKeyboardButton(text="❌ Скасувати", callback_data=f"admin_user_details:{tg_id}:{ref_page}")
        ]
    ])
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


@admin_router.callback_query(F.data.startswith("admin_delete_user_execute:"))
async def admin_delete_user_execute(callback: CallbackQuery):
    """Виконати видалення користувача"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    parts = callback.data.split(":")
    tg_id = int(parts[1])
    ref_page = int(parts[2]) if len(parts) > 2 else 1
    
    await callback.answer("Видаляю користувача...", show_alert=False)
    
    # Видаляємо з оперативної пам'яті воронки
    if tg_id in funnel_data:
        del funnel_data[tg_id]
        logger.info(f"[ADMIN] Видалено {tg_id} з funnel_data")
    
    # Видаляємо з БД
    success = await rq.delete_user_completely(tg_id)
    
    if success:
        text = (
            f"✅ <b>КОРИСТУВАЧА ВИДАЛЕНО</b>\n\n"
            f"🆔 ID: <code>{tg_id}</code>\n\n"
            f"Користувача повністю видалено з бази даних"
        )
        logger.info(f"[ADMIN] Admin {callback.from_user.id} видалив користувача {tg_id}")
    else:
        text = (
            f"❌ <b>ПОМИЛКА ВИДАЛЕННЯ</b>\n\n"
            f"🆔 ID: <code>{tg_id}</code>\n\n"
            f"Не вдалося видалити користувача. Перевірте логи."
        )
        logger.error(f"[ADMIN] Не вдалося видалити користувача {tg_id}")
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ До списку", callback_data=f"admin_users_list:{ref_page}")]
    ])
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


# ==================== АНАЛІТИКА ВОРОНКИ ====================
@admin_router.callback_query(F.data == "admin_funnel_analytics")
async def admin_funnel_analytics(callback: CallbackQuery):
    """Детальна аналітика воронки"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer("⏳ Завантажую статистику...", show_alert=False)
    
    # Отримуємо статистику
    stats = await rq.get_all_funnel_statistics()
    
    if not stats:
        text = "❌ <b>Помилка завантаження статистики</b>"
    else:
        total = stats.get("total_users", 0)
        completed = stats.get("completed", 0)
        in_progress = stats.get("in_progress", 0)
        completion_rate = stats.get("completion_rate", 0)
        
        # Топ 3 досвіду
        exp_stats = stats.get("by_experience", {})
        exp_top = sorted(exp_stats.items(), key=lambda x: x[1], reverse=True)[:3]
        
        # Топ 3 болей
        pain_stats = stats.get("by_pain", {})
        pain_top = sorted(pain_stats.items(), key=lambda x: x[1], reverse=True)[:3]
        
        # Топ 3 цілей
        goal_stats = stats.get("by_goal", {})
        goal_top = sorted(goal_stats.items(), key=lambda x: x[1], reverse=True)[:3]
        
        # Мапінг значень
        exp_map = {
            "newbie": "Новачок",
            "3_6_months": "3–6 міс",
            "about_year": "~рік",
            "luna_ftx": "LUNA/FTX"
        }
        
        pain_map = {
            "losses": "Зливи",
            "no_system": "Безсистемність",
            "scammers": "Інфоцигани",
            "dont_know_start": "Не знаю"
        }
        
        goal_map = {
            "less_errors": "Менше помилок",
            "stable": "Стабільність",
            "community": "Ком'юніті",
            "logic": "Логіка"
        }
        
        exp_text = "\n".join([f"  • {exp_map.get(k, k)}: {v}" for k, v in exp_top]) if exp_top else "  Немає даних"
        pain_text = "\n".join([f"  • {pain_map.get(k, k)}: {v}" for k, v in pain_top]) if pain_top else "  Немає даних"
        goal_text = "\n".join([f"  • {goal_map.get(k, k)}: {v}" for k, v in goal_top]) if goal_top else "  Немає даних"
        
        text = (
            f"<b>📊 АНАЛІТИКА ВОРОНКИ</b>\n"
            f"ℹ️ {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
            
            f"<b>📈 ЗАГАЛЬНА СТАТИСТИКА:</b>\n"
            f"👥 Всього користувачів: <b>{total}</b>\n"
            f"✅ Завершили: <b>{completed}</b>\n"
            f"🔄 В процесі: <b>{in_progress}</b>\n"
            f"📊 Конверсія: <b>{completion_rate}%</b>\n\n"
            
            f"<b>🎯 ТОП-3 ДОСВІД:</b>\n{exp_text}\n\n"
            f"<b>💔 ТОП-3 БОЛІ:</b>\n{pain_text}\n\n"
            f"<b>🎁 ТОП-3 ЦІЛІ:</b>\n{goal_text}"
        )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📥 Експорт CSV", callback_data="admin_export_funnel_csv")
        ],
        [
            InlineKeyboardButton(text="🔄 Оновити", callback_data="admin_funnel_analytics"),
            InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_main")
        ]
    ])
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    except:
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")


# ==================== ЕКСПОРТ СТАТИСТИКИ ====================
@admin_router.callback_query(F.data == "admin_export_funnel_csv")
async def admin_export_funnel_csv(callback: CallbackQuery):
    """Експорт статистики воронки у CSV"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ заборонено", show_alert=True)
        return
    
    await callback.answer("⏳ Генерую CSV...", show_alert=False)
    
    try:
        from database.models import FunnelProgress
        import csv
        from io import StringIO
        
        async with async_session() as session:
            result = await session.execute(select(FunnelProgress))
            all_progress = result.scalars().all()
            
            # Створюємо CSV
            output = StringIO()
            writer = csv.writer(output)
            
            # Заголовки
            writer.writerow(['TG_ID', 'Name', 'Experience', 'Pain_Points', 'Goal', 'Stage', 'Completed', 'Last_Updated'])
            
            # Дані
            import json
            for progress in all_progress:
                try:
                    data = json.loads(progress.data)
                    writer.writerow([
                        progress.tg_id,
                        data.get("name", ""),
                        data.get("experience", ""),
                        data.get("pain_points", ""),
                        data.get("goal", ""),
                        progress.stage,
                        "YES" if data.get("funnel_completed") else "NO",
                        progress.last_updated.strftime('%Y-%m-%d %H:%M:%S') if progress.last_updated else ""
                    ])
                except:
                    continue
            
            # Відправляємо файл
            csv_content = output.getvalue()
            from aiogram.types import BufferedInputFile
            
            file = BufferedInputFile(
                csv_content.encode('utf-8-sig'),  # BOM для Excel
                filename=f"funnel_stats_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            )
            
            await callback.message.answer_document(
                document=file,
                caption=f"📊 <b>Експорт статистики воронки</b>\n\n✅ Всього записів: {len(all_progress)}",
                parse_mode="HTML"
            )
            
            logger.info(f"[ADMIN] CSV експорт виконано адміном {callback.from_user.id}")
            
    except Exception as e:
        logger.error(f"Помилка експорту CSV: {e}")
        await callback.message.answer(
            f"❌ <b>Помилка експорту</b>\n\n{str(e)}",
            parse_mode="HTML"
        )

