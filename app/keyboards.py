
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder


keyboard_main = ReplyKeyboardMarkup(
    one_time_keyboard=False,
    keyboard=[
    [KeyboardButton(text="💳 Оплата")],
    # [KeyboardButton(text="💬 Чат"),  KeyboardButton(text="⭐ Особистий кабінет")]  # AI Chat disabled temporarily
    [KeyboardButton(text="⭐ Особистий кабінет")],
    [KeyboardButton(text="💬 Підтримка")]
    ],
        resize_keyboard=True,
        input_field_placeholder="select button"
        )



keyboard_llm = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="очистити історію спілкування", callback_data="llm_clear")],
    [InlineKeyboardButton(text="оплатити доступ", callback_data="llm_pay")],
    [InlineKeyboardButton(text="війти з чату", callback_data="llm_exit")],

    ])

keyboard_admin =  InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="кількість користовачів", callback_data="admin_countcusers")],
    [InlineKeyboardButton(text="кількість користувачі за неділю", callback_data="admin_countulastweek")],
    [InlineKeyboardButton(text="кількість користовачів за день", callback_data="admin_countutoday")],
    [InlineKeyboardButton(text="знайти по імені", callback_data="admin_searchname")],
    [InlineKeyboardButton(text="знайти по id", callback_data="admin_searchid")],
    [InlineKeyboardButton(text="скачати базу db", callback_data="admin_getdb")],
    [InlineKeyboardButton(text="скачати xls", callback_data="admin_getxls")],
    [InlineKeyboardButton(text="користувачі за сьогодні xls", callback_data="admin_getxlstoday")],
    [InlineKeyboardButton(text="зареєстровані сьогодні", callback_data="admin_regtoday")],
    [InlineKeyboardButton(text="зареєстровані за весь час", callback_data="admin_regalltime")],
    [InlineKeyboardButton(text="Influencers", callback_data="admin_showinfluencer")],
    [InlineKeyboardButton(text="Influencers reg", callback_data="admin_reginfluencer")],
    [InlineKeyboardButton(text="add Influencers", callback_data="admin_addinfluencer")]
    ])

keyboard_ipanel =  InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="кількість користовачів", callback_data="ipanel_countcusers")],
    [InlineKeyboardButton(text="загрузити xls", callback_data="ipanel_getxls")],
    ])

keyboard_payselect =  InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="карткою 💳", callback_data="paymethod_cash")],
    [InlineKeyboardButton(text="USDT 🪙", callback_data="paymethod_crypto")],
    ])

keyboard_gopay = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Оплатити", callback_data="pay_gopay")]
    ])

keyboard_gopayUSDT = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Відправив 🪙", callback_data="pay_gopayusdt")],
    [InlineKeyboardButton(text="Деталі по оплаті 📝", callback_data="pay_gopayinfo")]
    ])

