# 🚀 ЯК ЗАПУСТИТИ YAMATO BOT - ШВИДКИЙ ГАЙД

## ⚡ КРОК 1: Встановлення Залежностей (ОБОВ'ЯЗКОВО!)

```bash
pip install -r requirements.txt
```

Або через інтерактивний launcher (він встановить автоматично):
```bash
python launcher.py
```

---

## 🔧 КРОК 2: Налаштування Supabase (ОДИН РАЗ)

### 2.1 Створити Таблиці в Supabase

1. Відкрити https://app.supabase.com/project/coguelxapskhyrtedexe/sql/new
2. Скопіювати ВЕСЬ вміст файлу `supabase_schema.sql`
3. Вставити в SQL Editor
4. Натиснути **RUN** (або Ctrl+Enter)

### 2.2 Отримати Database Password

1. https://app.supabase.com/project/coguelxapskhyrtedexe/settings/database
2. Прокрутити до **Connection string**
3. Натиснути **Reset database password** якщо не знаєте пароль
4. Скопіювати новий пароль

### 2.3 Оновити `.env` файл

Відкрити `.env` та знайти рядок:
```env
SUPABASE_DB_PASSWORD=your_supabase_db_password_here
```

Замінити на реальний пароль:
```env
SUPABASE_DB_PASSWORD=ваш_справжній_пароль_тут
```

**⚠️ ВАЖЛИВО:** Решта налаштувань Supabase вже в `.env` та готові!

---

## 🎯 КРОК 3: ЗАПУСК!

### Варіант A: Через Launcher (РЕКОМЕНДОВАНО) ✅

**Windows:**
```bash
start_yamato.bat
```

**Або:**
```bash
python launcher.py
```

**Що побачите:**
```
🚀 YAMATO BOT ECOSYSTEM LAUNCHER
━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔍 Перевірка Python... ✅
🔍 Перевірка .env файлу... ✅
🔍 Перевірка залежностей... ✅
🔍 Перевірка бази даних... ✅

✅ ВСІ ПЕРЕВІРКИ ПРОЙДЕНО

🎯 ОБЕРІТЬ РЕЖИМ ЗАПУСКУ:

[1] 🤖 Основний режим
[2] 👁️  Режим супервізора  
[3] 📊 Перевірка статусу
[0] 🚪 Вихід

Ваш вибір: _
```

**Що вибрати:**
- **[1]** для звичайного запуску всіх ботів
- **[2]** для запуску з автоматичним перезапуском кожні 6 годин
- **[3]** щоб подивитись статус системи

---

### Варіант B: Прямий Запуск

```bash
# Всі боти разом
python main.py

# Або з супервізором
python supervisor.py
```

---

## 📊 ЩО ПОБАЧИТЕ В ЛОГАХ

### ✅ Успішний Запуск:

```
🚀 Starting Yamato Bot Ecosystem...
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🤖 Main Telegram Bot
📡 Discord Invite Bot
💳 YamatoPay Bot
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[🔵 YAMATO MAIN] ✅ Bot @YourBotName is ready
[💳 YAMATO PAY ] ✅ Bot @PaymentBot is ready
[📡 DISCORD    ] ✅ Logged in as BotName#1234

🔄 Supabase sync service started
✅ Initial Supabase sync completed
✅ Synced 150 users to Supabase
✅ Synced 80 subscriptions to Supabase

💓 Main bot keep-alive OK: @YourBot (12:34:56)
💓 Payment bot keep-alive OK: @PaymentBot (12:34:56)
```

### 🔄 Суpabase Синхронізація:

Кожні 5 хвилин:
```
🔄 Starting full sync to Supabase...
✅ Synced 150 users to Supabase
✅ Synced 80 subscriptions to Supabase
✅ Sync complete: 150 users, 80 subscriptions
```

---

## 🛑 ЯК ЗУПИНИТИ

Натиснути **Ctrl+C** в терміналі

Побачите:
```
⚠️ Received shutdown signal. Stopping bots...
🧹 Cleaning up...
✅ Supabase sync stopped
✅ Scheduler stopped
✅ Bot session closed
👋 Goodbye!
```

---

## 🆘 ПРОБЛЕМИ ПРИ ЗАПУСКУ?

### ❌ "Module not found"
```bash
pip install -r requirements.txt
```

### ❌ "Token not found"
Перевірте `.env` файл - токени мають бути там

### ❌ "Conflict: terminated by other getUpdates"
Інший бот вже запущений. Знайдіть процес:
```bash
# Windows
tasklist | findstr python

# Linux/Mac
ps aux | grep python
```

Зупиніть старий процес:
```bash
# Windows
taskkill /F /PID <process_id>

# Linux/Mac  
kill -9 <process_id>
```

### ❌ "Failed to connect to Supabase"
1. Перевірте `SUPABASE_DB_PASSWORD` в `.env`
2. Перевірте інтернет-з'єднання
3. Перевірте чи створені таблиці (Крок 2.1)

### ❌ Щось інше
```bash
python launcher.py
# Виберіть [3] для діагностики
```

---

## 📁 СТРУКТУРА ПІСЛЯ ЗАПУСКУ

```
YamatoBot_Portable/
│
├── db.sqlite3          # Локальна база даних
├── main.log            # Логи основного бота
├── yamatopay.log       # Логи платіжного бота
├── status.log          # Логи супервізора
├── status.json         # Поточний статус системи
│
└── ... (решта файлів)
```

---

## 🎯 ПЕРЕВІРКА ЩО ВСЕ ПРАЦЮЄ

### 1. Telegram Бот
Напишіть `/start` вашому боту в Telegram

### 2. Supabase
1. Відкрити https://app.supabase.com/project/coguelxapskhyrtedexe/editor
2. Вибрати таблицю `users`
3. Побачите синхронізовані дані

### 3. Логи
```bash
# Останні 20 рядків логів
tail -n 20 main.log       # Linux/Mac
Get-Content main.log -Tail 20  # Windows PowerShell
```

---

## 🔥 ШВИДКИЙ СТАРТ (ВСЕ В ОДНОМУ)

```bash
# 1. Встановити залежності
pip install -r requirements.txt

# 2. Налаштувати Supabase (один раз)
# - Виконати supabase_schema.sql в Supabase SQL Editor
# - Додати SUPABASE_DB_PASSWORD в .env

# 3. Запустити
python launcher.py
# Вибрати [1] або [2]

# Готово! 🎉
```

---

## 📚 ДЕТАЛЬНА ДОКУМЕНТАЦІЯ

- **SETUP_GUIDE.md** - Повна документація
- **SUPABASE_SETUP.md** - Детальне налаштування Supabase
- **QUICK_START.md** - Швидкий старт
- **AUDIT_REPORT.md** - Звіт про виправлені проблеми

---

## 💡 КОРИСНІ КОМАНДИ

```bash
# Перевірка статусу
python launcher.py   # [3] Перевірка статусу

# Тест Supabase
python test_supabase.py

# Перегляд логів
tail -f main.log          # Linux/Mac
Get-Content main.log -Wait  # Windows PowerShell

# Перевірка версії Python
python --version  # Має бути 3.10+
```

---

## ✅ ГОТОВО!

Тепер система запущена та працює! 🎉

**Що працює:**
- ✅ Telegram Main Bot (воронка + основний функціонал)
- ✅ Telegram Payment Bot (платежі та підписки)
- ✅ Discord Bot (автоматичні запрошення)
- ✅ Supabase Sync (автоматична синхронізація кожні 5 хв)
- ✅ Keep-alive моніторинг
- ✅ Автоматичний перезапуск (якщо вибрано супервізор)

**Насолоджуйтесь! 🚀**
