"""
Script to translate admin panel to Ukrainian and replace bracket tags with emoji
"""

import re

# Mapping of bracket tags to emoji
TAG_TO_EMOJI = {
    "[DASHBOARD]": "📊",
    "[INFO]": "ℹ️",
    "[STATS]": "📈",
    "[USER]": "👤",
    "[OK]": "✅",
    "[SYNC]": "🔄",
    "[START]": "🚀",
    "[DATABASE]": "💾",
    "[FUNNEL]": "📮",
    "[PAYMENT]": "💳",
    "[ERROR]": "❌",
    "[WARNING]": "⚠️",
    "[LIST]": "📋",
    "[NEW]": "🆕",
    "[BACK]": "⬅️",
    "[SEARCH]": "🔍",
    "[BROADCAST]": "📢",
    "[ID]": "🆔",
    "[NAME]": "📛",
    "[EMAIL]": "📧",
    "[PROMO]": "🎟️",
    "[CALENDAR]": "📅",
    "[LINK]": "🔗",
    "[TG]": "💬",
    "[DISCORD]": "🎮",
    "[EDIT]": "✏️",
    "[MESSAGE]": "💌",
    "[INPUT]": "⌨️",
    "[SELECT]": "👆",
    "[STATUS]": "📊",
    "[SCHEDULE]": "⏰",
    "[MANUAL]": "👨‍💻",
    "[SECURITY]": "🔒",
    "[MONEY]": "💰",
    "[CLEANUP]": "🧹",
    "[CONFIG]": "⚙️",
    "[TARGET]": "🎯",
    "[NEXT]": "➡️",
    "[QUERY]": "❓",
    "[TODO]": "📝",
}

# Translation dictionary (English -> Ukrainian)
TRANSLATIONS = {
    # Main menu
    "YAMATO ADMIN PANEL": "АДМІН-ПАНЕЛЬ YAMATO",
    "Admin": "Адмін",
    "Time": "Час",
    "Live Stats:": "Жива статистика:",
    "Active Subscriptions": "Активних підписок",
    "New Today": "Нових сьогодні",
    "New This Week": "Нових за тиждень",
    "Registrations Today": "Реєстрацій сьогодні",
    "Total Users": "Всього користувачів",
    "Funnel Status:": "Статус воронки:",
    "In Funnel": "У воронці",
    "Completed": "Завершено",
    "In Progress": "В процесі",
    
    # Buttons
    "Users": "Користувачі",
    "Stats": "Статистика",
    "Grant Access": "Видати доступ",
    "Send Block": "Надіслати блок",
    "Search User": "Пошук користувача",
    "Broadcast": "Розсилка",
    "Refresh Stats": "Оновити статистику",
    "Back": "Назад",
    "Menu": "Меню",
    "Main": "Головна",
    "Cancel": "Скасувати",
    "Confirm": "Підтвердити",
    
    # User management
    "USER MANAGEMENT": "УПРАВЛІННЯ КОРИСТУВАЧАМИ",
    "Select action:": "Оберіть дію:",
    "All Users": "Всі користувачі",
    "Active Subs": "Активні підписки",
    "Expiring Soon": "Закінчуються",
    "Recent Users": "Недавні",
    "Search": "Пошук",
    "Page": "Сторінка",
    "Total": "Всього",
    "Unknown": "Невідомо",
    "Not set": "Не вказано",
    
    # User card
    "USER CARD": "КАРТКА КОРИСТУВАЧА",
    "None": "Немає",
    "SUBSCRIPTION": "ПІДПИСКА",
    "Inactive": "Неактивна",
    "Active": "Активна",
    "Expired": "Закінчилася",
    "Expires": "Діє до",
    "Days left": "Днів залишилось",
    "FUNNEL STATUS": "СТАТУС ВОРОНКИ",
    "Not started": "Не розпочато",
    "In survey": "У анкеті",
    "Block": "Блок",
    "INVITES": "ЗАПРОШЕННЯ",
    "Edit Sub": "Редагувати підписку",
    "Reset Funnel": "Скинути воронку",
    "Send Message": "Надіслати повідомлення",
    "Back to List": "До списку",
    "View User": "Переглянути користувача",
    "View Details": "Детальніше",
    
    # Grant access
    "GRANT ACCESS": "ВИДАЧА ДОСТУПУ",
    "Send Telegram ID:": "Надішліть Telegram ID:",
    "Select duration:": "Оберіть тривалість:",
    "days": "днів",
    "Custom": "Свій варіант",
    "Enter custom number of days:": "Введіть кількість днів:",
    "Days must be between 1 and 3650. Try again:": "Днів має бути від 1 до 3650. Спробуйте ще раз:",
    "CONFIRM GRANT ACCESS": "ПІДТВЕРДЖЕННЯ ВИДАЧІ",
    "User": "Користувач",
    "Days": "Днів",
    "This will:": "Це виконає:",
    "Create Telegram invite": "• Створити Telegram запрошення",
    "Create Discord invite": "• Створити Discord запрошення",
    "Send onboarding": "• Надіслати онбординг",
    "Update database": "• Оновити базу даних",
    "Proceed?": "Продовжити?",
    "Processing...": "Обробка...",
    "Missing data": "Відсутні дані",
    
    # Grant access results
    "ACCESS GRANTED (WITH ISSUES)": "ДОСТУП ВИДАНО (З ПРОБЛЕМАМИ)",
    "Updated": "Оновлено",
    "DELIVERY FAILED": "ДОСТАВКА НЕ ВДАЛАСЯ",
    "User blocked bot or hasn't started chat": "Користувач заблокував бота або не розпочав чат",
    "Send manually:": "Надішліть вручну:",
    "Check Discord bot": "Перевірте Discord бота",
    "Ask user to send /start to bot": "Попросіть користувача надіслати /start боту",
    "ACCESS GRANTED SUCCESSFULLY": "ДОСТУП УСПІШНО ВИДАНО",
    "Actions completed:": "Виконані дії:",
    "Database updated": "База даних оновлена",
    "Onboarding sent": "Онбординг надіслано",
    "Telegram invite sent": "Telegram запрошення надіслано",
    "Discord invite requested": "Discord запрошення запитано",
    "FAILED TO GRANT ACCESS": "НЕ ВДАЛОСЯ ВИДАТИ ДОСТУП",
    "Error": "Помилка",
    "Check logs for details": "Перевірте логи для деталей",
    
    # Send block
    "SEND FUNNEL BLOCK": "НАДІСЛАТИ БЛОК ВОРОНКИ",
    "SEND BLOCK": "НАДІСЛАТИ БЛОК",
    "Choose block:": "Оберіть блок:",
    "Welcome": "Привітання",
    "Tutorial": "Туторіал",
    "After Tutorial": "Після туторіалу",
    "Sneak Peek": "Анонс",
    "Emotional": "Емоційний",
    "Survey": "Анкета",
    "Social Proof": "Соціальний доказ",
    "Conversion": "Конверсія",
    "Onboarding": "Онбординг",
    "Sending...": "Надсилання...",
    "User not selected": "Користувач не вибраний",
    "not implemented yet": "ще не реалізовано",
    "BLOCK SENT": "БЛОК НАДІСЛАНО",
    "Delivered successfully": "Успішно доставлено",
    "Send Another": "Надіслати ще",
    "FAILED TO SEND BLOCK": "НЕ ВДАЛОСЯ НАДІСЛАТИ БЛОК",
    
    # Search
    "SEARCH USER": "ПОШУК КОРИСТУВАЧА",
    "Enter search query:": "Введіть пошуковий запит:",
    "Telegram ID": "Telegram ID",
    "Name": "Ім'я",
    "Email": "Email",
    "FOUND BY ID": "ЗНАЙДЕНО ЗА ID",
    "SEARCH BY NAME/EMAIL NOT IMPLEMENTED": "ПОШУК ЗА ІМ'ЯМ/EMAIL НЕ РЕАЛІЗОВАНО",
    "Currently only search by Telegram ID is supported.": "Наразі підтримується лише пошук за Telegram ID.",
    "Your query": "Ваш запит",
    "Name/email search coming soon": "Пошук за ім'ям/email незабаром",
    
    # Statistics
    "DETAILED STATISTICS": "ДЕТАЛЬНА СТАТИСТИКА",
    "SUBSCRIPTIONS": "ПІДПИСКИ",
    "Today": "Сьогодні",
    "This week": "Цього тижня",
    "REGISTRATIONS": "РЕЄСТРАЦІЇ",
    "All time": "За весь час",
    "Conversion": "Конверсія",
    "FUNNEL STATS": "СТАТИСТИКА ВОРОНКИ",
    "In funnel": "У воронці",
    "In survey": "В анкеті",
    "In progress": "В процесі",
    "Completion rate": "Відсоток завершення",
    "Refresh": "Оновити",
    "Failed to load statistics": "Не вдалося завантажити статистику",
    
    # Reset funnel
    "RESET FUNNEL": "СКИДАННЯ ВОРОНКИ",
    "Clear funnel progress": "• Очистити прогрес воронки",
    "Cancel scheduled blocks": "• Скасувати заплановані блоки",
    "Reset survey data": "• Скинути дані анкети",
    "User will start from beginning": "Користувач почне спочатку",
    "Confirm Reset": "Підтвердити скидання",
    "FUNNEL RESET": "ВОРОНКУ СКИНУТО",
    "Progress cleared": "Прогрес очищено",
    "Scheduled blocks cancelled": "Заплановані блоки скасовано",
    "User will restart on next interaction": "Користувач почне заново при наступній взаємодії",
    "Reset failed": "Скидання не вдалося",
    "Resetting...": "Скидання...",
    
    # Broadcast
    "BROADCAST MESSAGE": "РОЗСИЛКА ПОВІДОМЛЕНЬ",
    "This feature is coming soon": "Ця функція незабаром",
    "Will allow sending messages to:": "Дозволить надсилати повідомлення:",
    "All users": "• Всім користувачам",
    "Active subscribers only": "• Тільки активним підписникам",
    "Users in funnel": "• Користувачам у воронці",
    "Custom filters": "• За власними фільтрами",
    
    # Errors and messages
    "Access denied": "Доступ заборонено",
    "У вас немає доступу до адмін-панелі.": "У вас немає доступу до адмін-панелі.",
    "Помилка завантаження статистики": "Помилка завантаження статистики",
    "Invalid ID. Try again:": "Некоректний ID. Спробуйте ще раз:",
    "Invalid number. Enter days as integer:": "Некоректне число. Введіть кількість днів цілим числом:",
    "Failed to refresh": "Не вдалося оновити",
    "Error refreshing dashboard": "Помилка оновлення панелі",
    "Error loading stats": "Помилка завантаження статистики",
}

def replace_tags_and_translate(text):
    """Replace bracket tags with emoji and translate text"""
    # First, replace all bracket tags with emoji
    for tag, emoji in TAG_TO_EMOJI.items():
        text = text.replace(tag, emoji)
    
    # Then translate specific strings (exact match for multi-word phrases)
    # Sort by length (longest first) to avoid partial replacements
    for eng, ukr in sorted(TRANSLATIONS.items(), key=lambda x: -len(x[0])):
        text = text.replace(eng, ukr)
    
    return text

def process_file(input_file, output_file):
    """Process the entire file"""
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Replace tags and translate
    processed_content = replace_tags_and_translate(content)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(processed_content)
    
    print(f"✅ Processed {input_file} -> {output_file}")
    print(f"📊 Replaced {sum(1 for tag in TAG_TO_EMOJI if tag in content)} bracket tags")
    print(f"🌍 Translated {sum(1 for eng in TRANSLATIONS if eng in content)} phrases")

if __name__ == "__main__":
    input_file = "app/admin_panel.py"
    output_file = "app/admin_panel_translated.py"
    
    process_file(input_file, output_file)
    print("\n✅ Translation complete!")
    print("📝 Review the output and replace the original file if everything looks good")
