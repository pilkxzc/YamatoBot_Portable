# 🚀 YAMATO BOT ECOSYSTEM - Повна Документація

## 📋 Зміст
1. [Огляд Системи](#огляд-системи)
2. [Встановлення](#встановлення)
3. [Налаштування](#налаштування)
4. [Запуск](#запуск)
5. [Знайдені та Виправлені Проблеми](#знайдені-та-виправлені-проблеми)
6. [Архітектура](#архітектура)
7. [Troubleshooting](#troubleshooting)

---

## 🎯 Огляд Системи

**Yamato Bot Ecosystem** - це комплексна система з 3 ботів:

### 1. 🤖 Main Telegram Bot (`bot.py`)
- Головний функціонал для користувачів
- Yamato Funnel (воронка продажу)
- Обробка команд та взаємодія з користувачами
- Інтеграція з базою даних та платіжними системами

### 2. 💳 Payment Bot (`yamatopay/bot.py`)
- Окремий бот для обробки платежів
- Підписки та транзакції
- Інтеграція з платіжними системами (USDT)
- Власна база даних та scheduler

### 3. 📡 Discord Bot (`discord/dis_bot.py`)
- Автоматичне управління запрошеннями Discord
- Синхронізація з Telegram ботом
- Видача ролей та доступу

---

## 🔧 Встановлення

### Вимоги:
- **Python 3.10+** або вище
- **pip** (менеджер пакетів Python)
- **Git** (опціонально)

### Крок 1: Клонування репозиторію
```bash
git clone <your-repo-url>
cd YamatoBot_Portable
```

### Крок 2: Встановлення залежностей
```bash
pip install -r requirements.txt
```

Основні пакети:
- `aiogram` - Telegram Bot framework
- `discord.py` - Discord Bot framework
- `aiosqlite` - Асинхронна база даних
- `python-dotenv` - Змінні середовища
- `colorama` - Кольоровий вивід
- `psutil` - Моніторинг процесів

---

## ⚙️ Налаштування

### 1. Створення `.env` файлу

Створіть файл `.env` в корені проекту:

```env
# Telegram Bot Tokens
ttoken=YOUR_MAIN_TELEGRAM_BOT_TOKEN
ttoken_payment=YOUR_PAYMENT_BOT_TOKEN

# Discord Bot Token
discord_token=YOUR_DISCORD_BOT_TOKEN

# Redis (опціонально, для синхронізації)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=

# Інше
WALLET=YOUR_CRYPTO_WALLET_ADDRESS
```

### 2. Налаштування `settings.json`

```json
{
  "admin_id": [YOUR_TELEGRAM_USER_ID],
  "group_id": [YOUR_TELEGRAM_GROUP_ID]
}
```

### 3. Налаштування `payment.json`

```json
{
  "prices": {
    "1_month": 100,
    "3_months": 250,
    "6_months": 450
  },
  "currency": "USD"
}
```

---

## 🚀 Запуск

### Метод 1: Інтерактивний Launcher (Рекомендовано) ✅

**Windows:**
```bash
start_yamato.bat
```

**Linux/Mac:**
```bash
python launcher.py
```

**Меню опцій:**
```
[1] 🤖 Основний режим - Запускає всі 3 боти одночасно
[2] 👁️  Режим супервізора - Автоматичний перезапуск кожні 6 годин
[3] 📊 Перевірка статусу - Інформація про систему
[0] 🚪 Вихід
```

### Метод 2: Прямий Запуск

**Основний режим:**
```bash
python main.py
```

**Режим супервізора:**
```bash
python supervisor.py
```

**Окремі боти:**
```bash
# Main bot
python bot.py

# Payment bot
python yamatopay/bot.py

# Discord bot
python discord/dis_bot.py
```

---

## 🔍 Знайдені та Виправлені Проблеми

### ❌ Проблема 1: Дублювання Хендлерів `/start`
**Опис:** В `app/yamato_funnel.py` було 2 хендлери з однаковим декоратором `@yamato_router.message(CommandStart())`

**Симптоми:**
- Бот обробляв команду `/start` двічі
- Конфлікти в логіці воронки
- Непередбачувана поведінка для нових користувачів

**Виправлення:**
```python
# ВИДАЛЕНО дублікат yamato_start_OLD()
# Залишено тільки один хендлер yamato_start()
```

**Локація:** `app/yamato_funnel.py`, рядки 362-460

---

### ⚠️ Проблема 2: Keep-Alive Не Перевіряв Реальний Статус

**Опис:** Функції `keep_alive()` в обох ботах просто виводили повідомлення, але не перевіряли чи бот дійсно відповідає

**Симптоми:**
- Бот міг "зависнути", але keep-alive показував OK
- Немає раннього виявлення проблем з підключенням
- Deadlock не детектувався

**Виправлення:**
```python
async def keep_alive(bot: Bot):
    """Поддерживает бота активным и проверяет его статус"""
    consecutive_failures = 0
    max_failures = 3
    
    while True:
        try:
            # Перевіряємо, що бот дійсно відповідає
            me = await asyncio.wait_for(bot.get_me(), timeout=5.0)
            print(f"💓 Bot keep-alive OK: @{me.username}")
            consecutive_failures = 0
        except asyncio.TimeoutError:
            consecutive_failures += 1
            if consecutive_failures >= max_failures:
                print(f"❌ Bot не відповідає {max_failures} раз підряд!")
                break
```

**Локації:**
- `bot.py` (Main bot)
- `yamatopay/bot.py` (Payment bot)

---

### 🔄 Проблема 3: Некоректне Підключення Keep-Alive

**Опис:** Keep-alive функція викликалась без передачі об'єкта bot

**Виправлення:**
```python
# ДО:
keep_alive_task = asyncio.create_task(keep_alive())

# ПІСЛЯ:
keep_alive_task = asyncio.create_task(keep_alive(bot))
```

---

### 📦 Проблема 4: Відсутність Централізованого Launcher

**Опис:** Не було зручного способу запустити всю систему

**Виправлення:**
- Створено `launcher.py` - інтерактивний launcher з меню
- Оновлено `start_yamato.bat` для запуску через launcher
- Додано перевірки: Python, .env, залежності, база даних

**Функціонал launcher:**
- ✅ Автоматична перевірка всіх вимог
- ✅ Встановлення відсутніх залежностей
- ✅ Вибір режиму запуску
- ✅ Перегляд статусу системи
- ✅ Кольоровий вивід для наочності

---

## 🏗️ Архітектура

### Структура Файлів

```
YamatoBot_Portable/
│
├── 🚀 launcher.py              # Головний launcher
├── 🎯 main.py                  # Запуск всіх ботів
├── 👁️  supervisor.py            # Моніторинг + авто-рестарт
├── 🤖 bot.py                   # Main Telegram bot
├── ⚙️  shared_config.py         # Спільна конфігурація
├── 🛠️  console_fix.py           # Фікси для Windows консолі
│
├── app/                        # Main bot modules
│   ├── yamato_funnel.py       # 🔥 Воронка продажу
│   ├── handlers.py            # Обробники команд
│   ├── keyboards.py           # Клавіатури
│   ├── middlewares.py         # Middleware
│   ├── admin_panel.py         # Адмін панель
│   └── ...
│
├── yamatopay/                  # Payment bot
│   ├── bot.py                 # 💳 Payment bot entry
│   └── app/
│       ├── handlers_clean.py  # Payment handlers
│       └── ...
│
├── discord/                    # Discord bot
│   └── dis_bot.py             # 📡 Discord bot
│
├── database/                   # База даних
│   ├── models.py              # SQLAlchemy моделі
│   ├── requests.py            # DB запити
│   └── funnel_storage.py      # Зберігання воронки
│
└── scripts/                    # Допоміжні скрипти
```

### Потік Даних

```
┌─────────────────────────────────────────────┐
│         👤 Користувач                        │
└──────────────┬──────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────┐
│  🤖 Main Telegram Bot                       │
│  ├─ Yamato Funnel (воронка)                │
│  ├─ Command Handlers                        │
│  └─ Admin Panel                             │
└──────────────┬──────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────┐
│  💾 Shared Database (SQLite)                │
│  ├─ Users                                   │
│  ├─ Subscriptions                           │
│  └─ Funnel Progress                         │
└──────────────┬──────────────────────────────┘
               │
     ┌─────────┴─────────┐
     ▼                   ▼
┌──────────────┐  ┌──────────────┐
│💳 Payment Bot│  │📡 Discord Bot│
│ (yamatopay)  │  │              │
└──────────────┘  └──────────────┘
```

---

## 🩺 Troubleshooting

### Проблема: Бот не запускається

**Рішення:**
1. Перевірте версію Python: `python --version` (має бути 3.10+)
2. Перевірте токени в `.env`
3. Встановіть залежності: `pip install -r requirements.txt`
4. Перевірте логи: `main.log`, `yamatopay.log`, `status.log`

### Проблема: "Conflict: terminated by other getUpdates"

**Причина:** Інший процес бота вже запущений

**Рішення:**
1. Знайдіть запущені процеси:
   ```bash
   # Windows
   tasklist | findstr python
   
   # Linux/Mac
   ps aux | grep python
   ```
2. Зупиніть старі процеси:
   ```bash
   # Windows
   taskkill /F /PID <process_id>
   
   # Linux/Mac
   kill -9 <process_id>
   ```

### Проблема: База даних заблокована

**Рішення:**
```bash
# Закрийте всі запущені боти
# Перевірте базу даних
python check_db.py

# Якщо не допомагає - видаліть і створіть заново
# (УВАГА: втратите дані!)
rm db.sqlite3
python bot.py  # Створить нову БД
```

### Проблема: Keep-alive показує timeout

**Можливі причини:**
- Проблеми з інтернет-з'єднанням
- Telegram API недоступний
- Бот заблоковано
- Deadlock в коді

**Рішення:**
1. Перевірте інтернет
2. Перевірте статус Telegram API: https://status.telegram.org/
3. Перезапустіть бота через supervisor
4. Перегляньте логи на помилки

### Проблема: Discord бот не підключається

**Рішення:**
1. Перевірте `discord_token` в `.env`
2. Увімкніть всі Privileged Gateway Intents в Discord Developer Portal:
   - PRESENCE INTENT
   - SERVER MEMBERS INTENT
   - MESSAGE CONTENT INTENT
3. Перевірте права бота на сервері

---

## 📊 Моніторинг

### Файли Логів

- `main.log` - Основний бот
- `yamatopay.log` - Payment бот
- `status.log` - Супервізор
- `status.json` - Поточний статус системи

### Перевірка Статусу

```bash
# Через launcher
python launcher.py
# Виберіть [3] Перевірка статусу

# Або прямо
cat status.json
```

### Приклад `status.json`:
```json
{
  "timestamp": "2026-01-04T12:00:00Z",
  "main.py": {
    "status": "running",
    "uptime_seconds": 3600
  },
  "yamatopay/bot.py": {
    "status": "running",
    "uptime_seconds": 3600
  }
}
```

---

## 🔐 Безпека

### Рекомендації:
1. ✅ Ніколи не комітьте `.env` в Git
2. ✅ Використовуйте різні токени для dev/prod
3. ✅ Регулярно робіть backup бази даних
4. ✅ Обмежте доступ до `admin_id` в `settings.json`
5. ✅ Використовуйте HTTPS для webhook (якщо міграція на webhook)

---

## 📈 Оптимізація

### Налаштування Connection Pool (вже застосовано):
```python
if hasattr(bot.session, '_connector'):
    bot.session._connector._limit = 100
    bot.session._connector._limit_per_host = 30
    bot.session._connector._keepalive_timeout = 30
```

### Supervisor Auto-Restart:
- Перезапуск кожні 6 годин для запобігання витоку пам'яті
- Graceful shutdown з 30-секундним таймаутом
- Автоматичне відновлення після краху

---

## 🆘 Підтримка

Якщо виникли проблеми:

1. Перевірте цей README
2. Перегляньте логи
3. Використайте `launcher.py` для діагностики
4. Створіть issue в репозиторії

---

## 📝 Changelog

### v2.0 (2026-01-04)
- ✅ Виправлено дублювання хендлерів `/start`
- ✅ Покращено keep-alive з реальною перевіркою статусу
- ✅ Створено універсальний launcher
- ✅ Оновлено всі боти з кращою обробкою помилок
- ✅ Покращено логування та моніторинг

### v1.0
- Початковий реліз

---

## 📜 Ліцензія

Приватний проект. Всі права захищені.

---

**Made with ❤️ by Yamato Team**
