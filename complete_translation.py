"""
Complete translation script for admin_panel.py
Replaces ALL remaining English text and bracket tags with Ukrainian and emoji
"""

import re

# Read the file
with open('app/admin_panel.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Dictionary of ALL replacements needed
replacements = {
    # Access denied messages
    '"[ERROR] Access denied"': '"❌ Доступ заборонено"',
    '"[ERROR] Missing data"': '"❌ Відсутні дані"',
    '"[SYNC] Processing..."': '"🔄 Обробка..."',
    '"[SYNC] Sending..."': '"🔄 Надсилання..."',
    '"[SYNC] Resetting..."': '"🔄 Скидання..."',
    '"[ERROR] User not selected"': '"❌ Користувач не вибраний"',
    '"[ERROR] Reset failed"': '"❌ Скидання не вдалося"',
    '"[WARNING] Block {block_num} not implemented yet"': '"⚠️ Блок {block_num} ще не реалізовано"',
    
    # Grant access confirmation
    '"<b>[WARNING] CONFIRM GRANT ACCESS</b>': '"<b>⚠️ ПІДТВЕРДЖЕННЯ ВИДАЧІ ДОСТУПУ</b>',
    '"[USER] User: <code>{user_id}</code>': '"👤 Користувач: <code>{user_id}</code>',
    '"[USER] User: <code>{target_user_id}</code>': '"👤 Користувач: <code>{target_user_id}</code>',
    '"[CALENDAR] Days: <b>{days}</b>': '"📅 Днів: <b>{days}</b>',
    '"[CALENDAR] Expires: {(datetime.now() + timedelta(days=days)).strftime': '"📅 Діє до: {(datetime.now() + timedelta(days=days)).strftime',
    '"[INFO] This will:': '"ℹ️ Це виконає:',
    '"• Create Telegram invite': '"• Створить Telegram запрошення',
    '"• Create Discord invite': '"• Створить Discord запрошення',  
    '"• Send onboarding': '"• Надішле онбординг',
    '"• Update database': '"• Оновить базу даних',
    '"[WARNING] Proceed?"': '"⚠️ Продовжити?"',
    '"[OK] Confirm"': '"✅ Підтвердити"',
    '"[ERROR] Cancel"': '"❌ Скасувати"',
    '"[ERROR] Days must be between 1 and 3650. Try again:"': '"❌ Днів має бути від 1 до 3650. Спробуйте ще раз:"',
    '"[ERROR] Invalid number. Enter days as integer:"': '"❌ Некоректне число. Введіть кількість днів:"',
    
    # Grant access results  
    '"[WARNING] <b>ACCESS GRANTED (WITH ISSUES)</b>': '"⚠️ <b>ДОСТУП ВИДАНО (З ПРОБЛЕМАМИ)</b>',
    '"[CALENDAR] Days: {days}': '"📅 Днів: {days}',
    '"[OK] Database: Updated': '"✅ База даних: Оновлено',
    '"<b>[ERROR] DELIVERY FAILED</b>': '"<b>❌ ДОСТАВКА НЕ ВДАЛАСЯ</b>',
    '"[INFO] User blocked bot or hasn': '"ℹ️ Користувач заблокував бота або не розпочав чат',
    '"<b>[MANUAL] Send manually:</b>': '"<b>👨‍💻 Надішліть вручну:</b>',
    '"[TG] {invite_link or': '"💬 {invite_link or',
    '"[DISCORD] Check Discord bot': '"🎮 Перевірте Discord бота',
    '"[INFO] Ask user to send /start to bot"': '"ℹ️ Попросіть користувача надіслати /start боту"',
    '"[OK] <b>ACCESS GRANTED SUCCESSFULLY</b>': '"✅ <b>ДОСТУП УСПІШНО ВИДАНО</b>',
    '"[CALENDAR] Expires: {expiration.strftime': '"📅 Діє до: {expiration.strftime',
    '"<b>[STATUS] Actions completed:</b>': '"<b>📊 Виконані дії:</b>',
    '"[OK] Database updated': '"✅ База даних оновлена',
    "\"{'[OK]' if onboarding_sent else '[ERROR]'} Onboarding sent\"": "\"{'✅' if onboarding_sent else '❌'} Онбординг надіслано\"",
    "\"{'[OK]' if telegram_invite_sent else '[ERROR]'} Telegram invite sent\"": "\"{'✅' if telegram_invite_sent else '❌'} Telegram запрошення надіслано\"",
    "\"{'[OK]' if discord_requested else '[ERROR]'} Discord invite requested\"": "\"{'✅' if discord_requested else '❌'} Discord запрошення запитано\"",
    '"[WARNING] Telegram: {telegram_error}"': '"⚠️ Telegram: {telegram_error}"',
    '"[USER] View User"': '"👤 Переглянути користувача"',
    '"[BACK] Main"': '"⬅️ Головна"',
    '"[ERROR] <b>FAILED TO GRANT ACCESS</b>': '"❌ <b>НЕ ВДАЛОСЯ ВИДАТИ ДОСТУП</b>',
    '"[ERROR] Error: <code>{str(e)}</code>': '"❌ Помилка: <code>{str(e)}</code>',
    '"[INFO] Check logs for details"': '"ℹ️ Перевірте логи для деталей"',
    
    # Send block section
    '"<b>[FUNNEL] SEND FUNNEL BLOCK</b>': '"<b>📮 НАДІСЛАТИ БЛОК ВОРОНКИ</b>',
    '"<b>[FUNNEL] SEND BLOCK</b>': '"<b>📮 НАДІСЛАТИ БЛОК</b>',
    '"[INPUT] Send Telegram ID:"': '"⌨️ Надішліть Telegram ID:"',
    '"[SELECT] Choose block:"': '"👆 Оберіть блок:"',
    '"<b>[PAYMENT] GRANT ACCESS</b>': '"<b>💳 ВИДАЧА ДОСТУПУ</b>',
    '"1. Welcome"': '"1️⃣ Привітання"',
    '"2. Tutorial"': '"2️⃣ Туторіал"',
    '"3. After Tutorial"': '"3️⃣ Після туторіалу"',
    '"4. Sneak Peek"': '"4️⃣ Анонс"',
    '"5. Emotional"': '"5️⃣ Емоційний"',
    '"6. Survey"': '"6️⃣ Анкета"',
    '"7. Social Proof"': '"7️⃣ Соціальний доказ"',
    '"8. Conversion"': '"8️⃣ Конверсія"',
    '"9. Onboarding"': '"9️⃣ Онбординг"',
    '"[BACK] Cancel"': '"❌ Скасувати"',
    '"[OK] <b>BLOCK SENT</b>': '"✅ <b>БЛОК НАДІСЛАНО</b>',
    '"[FUNNEL] Block: {block_num}. {block_name}': '"📮 Блок: {block_num}. {block_name}',
    '"[STATUS] Delivered successfully"': '"📊 Успішно доставлено"',
    '"[FUNNEL] Send Another"': '"📮 Надіслати ще"',
    '"[ERROR] <b>FAILED TO SEND BLOCK</b>': '"❌ <b>НЕ ВДАЛОСЯ НАДІСЛАТИ БЛОК</b>',
    
    # Search section
    '"<b>[SEARCH] SEARCH USER</b>': '"<b>🔍 ПОШУК КОРИСТУВАЧА</b>',
    '"[INPUT] Enter search query:': '"⌨️ Введіть пошуковий запит:',
    '"• Telegram ID': '"• Telegram ID',
    '"• Name': '"• Ім\'я',
    '"• Email"': '"• Email"',
    '"[OK] <b>FOUND BY ID</b>': '"✅ <b>ЗНАЙДЕНО ЗА ID</b>',
    '"[USER] ID: <code>{user_id}</code>': '"👤 ID: <code>{user_id}</code>',
    '"[NAME] Name: {name_email[0] or': '"📛 Ім\'я: {name_email[0] or',
    '"[EMAIL] Email: {name_email[1] or': '"📧 Email: {name_email[1] or',
    '"[WARNING] <b>SEARCH BY NAME/EMAIL NOT IMPLEMENTED</b>': '"⚠️ <b>ПОШУК ЗА ІМ\'ЯМ/EMAIL НЕ РЕАЛІЗОВАНО</b>',
    '"[INFO] Currently only search by Telegram ID is supported.': '"ℹ️ Наразі підтримується лише пошук за Telegram ID.',
    '"[QUERY] Your query: <code>{query}</code>': '"❓ Ваш запит: <code>{query}</code>',
    '"[TODO] Name/email search coming soon"': '"📝 Пошук за ім\'ям/email незабаром"',
    
    # Statistics section
    '"<b>[STATS] DETAILED STATISTICS</b>': '"<b>📈 ДЕТАЛЬНА СТАТИСТИКА</b>',
    '"<b>[PAYMENT] SUBSCRIPTIONS</b>': '"<b>💳 ПІДПИСКИ</b>',
    '"[OK] Active: <b>{active_subs}</b>': '"✅ Активних: <b>{active_subs}</b>',
    '"[NEW] Today: {today_new}': '"🆕 Сьогодні: {today_new}',
    '"[CALENDAR] This week: {week_new}': '"📅 Цього тижня: {week_new}',
    '"<b>[USER] REGISTRATIONS</b>': '"<b>👤 РЕЄСТРАЦІЇ</b>',
    '"[NEW] Today: {reg_today}': '"🆕 Сьогодні: {reg_today}',
    '"[DATABASE] All time: {reg_all}': '"💾 За весь час: {reg_all}',
    '"[STATS] Conversion: <b>{conversion_rate:.1f}%</b>': '"📈 Конверсія: <b>{conversion_rate:.1f}%</b>',
    '"<b>[FUNNEL] FUNNEL STATS</b>': '"<b>📮 СТАТИСТИКА ВОРОНКИ</b>',
    '"[INFO] In funnel: {funnel_users}': '"ℹ️ У воронці: {funnel_users}',
    '"[OK] Completed: {completed}': '"✅ Завершено: {completed}',
    '"[SYNC] In survey: {in_survey}': '"🔄 В анкеті: {in_survey}',
    '"[WARNING] In progress: {in_progress}': '"⚠️ В процесі: {in_progress}',
    '"[STATS] Completion rate: <b>{(completed/funnel_users*100) if funnel_users > 0 else 0:.1f}%</b>"': '"📈 Відсоток завершення: <b>{(completed/funnel_users*100) if funnel_users > 0 else 0:.1f}%</b>"',
    '"[SYNC] Refresh"': '"🔄 Оновити"',
    '"[ERROR] Failed to load statistics"': '"❌ Не вдалося завантажити статистику"',
    
    # Reset funnel section
    '"<b>[WARNING] RESET FUNNEL</b>': '"<b>⚠️ СКИДАННЯ ВОРОНКИ</b>',
    '"[INFO] This will:': '"ℹ️ Це виконає:',
    '"• Clear funnel progress': '"• Очистить прогрес воронки',
    '"• Cancel scheduled blocks': '"• Скасує заплановані блоки',
    '"• Reset survey data': '"• Скине дані анкети',
    '"[WARNING] User will start from beginning': '"⚠️ Користувач почне спочатку',
    '"Proceed?"': '"Продовжити?"',
    '"[OK] Confirm Reset"': '"✅ Підтвердити скидання"',
    '"[OK] <b>FUNNEL RESET</b>': '"✅ <b>ВОРОНКУ СКИНУТО</b>',
    '"[OK] Progress cleared': '"✅ Прогрес очищено',
    '"[OK] Scheduled blocks cancelled': '"✅ Заплановані блоки скасовано',
    '"[INFO] User will restart on next interaction"': '"ℹ️ Користувач почне заново при наступній взаємодії"',
    
    # Broadcast section
    '"<b>[BROADCAST] BROADCAST MESSAGE</b>': '"<b>📢 РОЗСИЛКА ПОВІДОМЛЕНЬ</b>',
    '"[WARNING] This feature is coming soon': '"⚠️ Ця функція незабаром',
    '"[INFO] Will allow sending messages to:': '"ℹ️ Дозволить надсилати повідомлення:',
    '"• All users': '"• Всім користувачам',
    '"• Active subscribers only': '"• Тільки активним підписникам',
    '"• Users in funnel': '"• Користувачам у воронці',
    '"• Custom filters"': '"• За власними фільтрами"',
    
    # Custom days input
    '"<b>[PAYMENT] GRANT ACCESS</b>\\n\\n"': '"<b>💳 ВИДАЧА ДОСТУПУ</b>\\n\\n"',
    '"[INPUT] Enter custom number of days:"': '"⌨️ Введіть кількість днів:"',
}

# Apply all replacements
for old, new in replacements.items():
    content = content.replace(old, new)

# Write back
with open('app/admin_panel.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ Переклад завершено!")
print(f"📝 Виконано {len(replacements)} замін")
