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
    '"❌ Access denied"': '"❌ Доступ заборонено"',
    '"❌ Missing data"': '"❌ Відсутні дані"',
    '"🔄 Processing..."': '"🔄 Обробка..."',
    '"🔄 Sending..."': '"🔄 Надсилання..."',
    '"🔄 Resetting..."': '"🔄 Скидання..."',
    '"❌ User not selected"': '"❌ Користувач не вибраний"',
    '"❌ Reset failed"': '"❌ Скидання не вдалося"',
    '"⚠️ Block {block_num} not implemented yet"': '"⚠️ Блок {block_num} ще не реалізовано"',
    
    # Grant access confirmation
    '"<b>⚠️ CONFIRM GRANT ACCESS</b>': '"<b>⚠️ ПІДТВЕРДЖЕННЯ ВИДАЧІ ДОСТУПУ</b>',
    '"👤 User: <code>{user_id}</code>': '"👤 Користувач: <code>{user_id}</code>',
    '"👤 User: <code>{target_user_id}</code>': '"👤 Користувач: <code>{target_user_id}</code>',
    '"[CALENDAR] Days: <b>{days}</b>': '"📅 Днів: <b>{days}</b>',
    '"[CALENDAR] Expires: {(datetime.now() + timedelta(days=days)).strftime': '"📅 Діє до: {(datetime.now() + timedelta(days=days)).strftime',
    '"ℹ️ This will:': '"ℹ️ Це виконає:',
    '"• Create Telegram invite': '"• Створить Telegram запрошення',
    '"• Create Discord invite': '"• Створить Discord запрошення',  
    '"• Send onboarding': '"• Надішле онбординг',
    '"• Update database': '"• Оновить базу даних',
    '"⚠️ Proceed?"': '"⚠️ Продовжити?"',
    '"✅ Confirm"': '"✅ Підтвердити"',
    '"❌ Cancel"': '"❌ Скасувати"',
    '"❌ Days must be between 1 and 3650. Try again:"': '"❌ Днів має бути від 1 до 3650. Спробуйте ще раз:"',
    '"❌ Invalid number. Enter days as integer:"': '"❌ Некоректне число. Введіть кількість днів:"',
    
    # Grant access results  
    '"⚠️ <b>ACCESS GRANTED (WITH ISSUES)</b>': '"⚠️ <b>ДОСТУП ВИДАНО (З ПРОБЛЕМАМИ)</b>',
    '"[CALENDAR] Days: {days}': '"📅 Днів: {days}',
    '"✅ Database: Updated': '"✅ База даних: Оновлено',
    '"<b>❌ DELIVERY FAILED</b>': '"<b>❌ ДОСТАВКА НЕ ВДАЛАСЯ</b>',
    '"ℹ️ User blocked bot or hasn': '"ℹ️ Користувач заблокував бота або не розпочав чат',
    '"<b>[MANUAL] Send manually:</b>': '"<b>👨‍💻 Надішліть вручну:</b>',
    '"[TG] {invite_link or': '"💬 {invite_link or',
    '"[DISCORD] Check Discord bot': '"🎮 Перевірте Discord бота',
    '"ℹ️ Ask user to send /start to bot"': '"ℹ️ Попросіть користувача надіслати /start боту"',
    '"✅ <b>ACCESS GRANTED SUCCESSFULLY</b>': '"✅ <b>ДОСТУП УСПІШНО ВИДАНО</b>',
    '"[CALENDAR] Expires: {expiration.strftime': '"📅 Діє до: {expiration.strftime',
    '"<b>[STATUS] Actions completed:</b>': '"<b>📊 Виконані дії:</b>',
    '"✅ Database updated': '"✅ База даних оновлена',
    "\"{'✅' if onboarding_sent else '❌'} Onboarding sent\"": "\"{'✅' if onboarding_sent else '❌'} Онбординг надіслано\"",
    "\"{'✅' if telegram_invite_sent else '❌'} Telegram invite sent\"": "\"{'✅' if telegram_invite_sent else '❌'} Telegram запрошення надіслано\"",
    "\"{'✅' if discord_requested else '❌'} Discord invite requested\"": "\"{'✅' if discord_requested else '❌'} Discord запрошення запитано\"",
    '"⚠️ Telegram: {telegram_error}"': '"⚠️ Telegram: {telegram_error}"',
    '"👤 View User"': '"👤 Переглянути користувача"',
    '"[BACK] Main"': '"⬅️ Головна"',
    '"❌ <b>FAILED TO GRANT ACCESS</b>': '"❌ <b>НЕ ВДАЛОСЯ ВИДАТИ ДОСТУП</b>',
    '"❌ Error: <code>{str(e)}</code>': '"❌ Помилка: <code>{str(e)}</code>',
    '"ℹ️ Check logs for details"': '"ℹ️ Перевірте логи для деталей"',
    
    # Send block section
    '"<b>[FUNNEL] SEND FUNNEL BLOCK</b>': '"<b>📮 НАДІСЛАТИ БЛОК ВОРОНКИ</b>',
    '"<b>[FUNNEL] SEND BLOCK</b>': '"<b>📮 НАДІСЛАТИ БЛОК</b>',
    '"[INPUT] Send Telegram ID:"': '"⌨️ Надішліть Telegram ID:"',
    '"[SELECT] Choose block:"': '"👆 Оберіть блок:"',
    '"<b>💳 GRANT ACCESS</b>': '"<b>💳 ВИДАЧА ДОСТУПУ</b>',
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
    '"✅ <b>BLOCK SENT</b>': '"✅ <b>БЛОК НАДІСЛАНО</b>',
    '"[FUNNEL] Block: {block_num}. {block_name}': '"📮 Блок: {block_num}. {block_name}',
    '"[STATUS] Delivered successfully"': '"📊 Успішно доставлено"',
    '"[FUNNEL] Send Another"': '"📮 Надіслати ще"',
    '"❌ <b>FAILED TO SEND BLOCK</b>': '"❌ <b>НЕ ВДАЛОСЯ НАДІСЛАТИ БЛОК</b>',
    
    # Search section
    '"<b>[SEARCH] SEARCH USER</b>': '"<b>🔍 ПОШУК КОРИСТУВАЧА</b>',
    '"[INPUT] Enter search query:': '"⌨️ Введіть пошуковий запит:',
    '"• Telegram ID': '"• Telegram ID',
    '"• Name': '"• Ім\'я',
    '"• Email"': '"• Email"',
    '"✅ <b>FOUND BY ID</b>': '"✅ <b>ЗНАЙДЕНО ЗА ID</b>',
    '"👤 ID: <code>{user_id}</code>': '"👤 ID: <code>{user_id}</code>',
    '"[NAME] Name: {name_email[0] or': '"📛 Ім\'я: {name_email[0] or',
    '"[EMAIL] Email: {name_email[1] or': '"📧 Email: {name_email[1] or',
    '"⚠️ <b>SEARCH BY NAME/EMAIL NOT IMPLEMENTED</b>': '"⚠️ <b>ПОШУК ЗА ІМ\'ЯМ/EMAIL НЕ РЕАЛІЗОВАНО</b>',
    '"ℹ️ Currently only search by Telegram ID is supported.': '"ℹ️ Наразі підтримується лише пошук за Telegram ID.',
    '"[QUERY] Your query: <code>{query}</code>': '"❓ Ваш запит: <code>{query}</code>',
    '"[TODO] Name/email search coming soon"': '"📝 Пошук за ім\'ям/email незабаром"',
    
    # Statistics section
    '"<b>📈 DETAILED STATISTICS</b>': '"<b>📈 ДЕТАЛЬНА СТАТИСТИКА</b>',
    '"<b>💳 SUBSCRIPTIONS</b>': '"<b>💳 ПІДПИСКИ</b>',
    '"✅ Active: <b>{active_subs}</b>': '"✅ Активних: <b>{active_subs}</b>',
    '"[NEW] Today: {today_new}': '"🆕 Сьогодні: {today_new}',
    '"[CALENDAR] This week: {week_new}': '"📅 Цього тижня: {week_new}',
    '"<b>👤 REGISTRATIONS</b>': '"<b>👤 РЕЄСТРАЦІЇ</b>',
    '"[NEW] Today: {reg_today}': '"🆕 Сьогодні: {reg_today}',
    '"💾 All time: {reg_all}': '"💾 За весь час: {reg_all}',
    '"📈 Conversion: <b>{conversion_rate:.1f}%</b>': '"📈 Конверсія: <b>{conversion_rate:.1f}%</b>',
    '"<b>[FUNNEL] FUNNEL STATS</b>': '"<b>📮 СТАТИСТИКА ВОРОНКИ</b>',
    '"ℹ️ In funnel: {funnel_users}': '"ℹ️ У воронці: {funnel_users}',
    '"✅ Completed: {completed}': '"✅ Завершено: {completed}',
    '"🔄 In survey: {in_survey}': '"🔄 В анкеті: {in_survey}',
    '"⚠️ In progress: {in_progress}': '"⚠️ В процесі: {in_progress}',
    '"📈 Completion rate: <b>{(completed/funnel_users*100) if funnel_users > 0 else 0:.1f}%</b>"': '"📈 Відсоток завершення: <b>{(completed/funnel_users*100) if funnel_users > 0 else 0:.1f}%</b>"',
    '"🔄 Refresh"': '"🔄 Оновити"',
    '"❌ Failed to load statistics"': '"❌ Не вдалося завантажити статистику"',
    
    # Reset funnel section
    '"<b>⚠️ RESET FUNNEL</b>': '"<b>⚠️ СКИДАННЯ ВОРОНКИ</b>',
    '"ℹ️ This will:': '"ℹ️ Це виконає:',
    '"• Clear funnel progress': '"• Очистить прогрес воронки',
    '"• Cancel scheduled blocks': '"• Скасує заплановані блоки',
    '"• Reset survey data': '"• Скине дані анкети',
    '"⚠️ User will start from beginning': '"⚠️ Користувач почне спочатку',
    '"Proceed?"': '"Продовжити?"',
    '"✅ Confirm Reset"': '"✅ Підтвердити скидання"',
    '"✅ <b>FUNNEL RESET</b>': '"✅ <b>ВОРОНКУ СКИНУТО</b>',
    '"✅ Progress cleared': '"✅ Прогрес очищено',
    '"✅ Scheduled blocks cancelled': '"✅ Заплановані блоки скасовано',
    '"ℹ️ User will restart on next interaction"': '"ℹ️ Користувач почне заново при наступній взаємодії"',
    
    # Broadcast section
    '"<b>[BROADCAST] BROADCAST MESSAGE</b>': '"<b>📢 РОЗСИЛКА ПОВІДОМЛЕНЬ</b>',
    '"⚠️ This feature is coming soon': '"⚠️ Ця функція незабаром',
    '"ℹ️ Will allow sending messages to:': '"ℹ️ Дозволить надсилати повідомлення:',
    '"• All users': '"• Всім користувачам',
    '"• Active subscribers only': '"• Тільки активним підписникам',
    '"• Users in funnel': '"• Користувачам у воронці',
    '"• Custom filters"': '"• За власними фільтрами"',
    
    # Custom days input
    '"<b>💳 GRANT ACCESS</b>\\n\\n"': '"<b>💳 ВИДАЧА ДОСТУПУ</b>\\n\\n"',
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
