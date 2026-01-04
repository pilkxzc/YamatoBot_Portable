# 🔗 SUPABASE INTEGRATION GUIDE

## 📋 Покрокова Інструкція

### 1️⃣ Налаштування Supabase

#### Крок 1: Створення Таблиць
1. Відкрийте [Supabase Dashboard](https://app.supabase.com/)
2. Виберіть ваш проект: `coguelxapskhyrtedexe`
3. Перейдіть в **SQL Editor**
4. Скопіюйте вміст файлу `supabase_schema.sql`
5. Вставте в SQL Editor та виконайте (кнопка **RUN**)

#### Крок 2: Отримання Credentials

**API URL:**
```
https://coguelxapskhyrtedexe.supabase.co
```

**Anon/Public Key** (вже в `.env`):
```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImNvZ3VlbHhhcHNraHlydGVkZXhlIiwicm9sZSI6ImFub24iLCJpYXQiOjE3MzYwMjA5NzUsImV4cCI6MjA1MTU5Njk3NX0.OjW8KjPvPLCWqhOlXaHPOBMlDw6vbjpQQHlpXHdCHJg
```

**Database Password:**
1. В Supabase Dashboard → **Settings** → **Database**
2. Скопіюйте пароль від PostgreSQL
3. Додайте в `.env`:
   ```env
   SUPABASE_DB_PASSWORD=your_actual_password_here
   ```

---

### 2️⃣ Встановлення Залежностей

```bash
pip install supabase postgrest psycopg2-binary
```

Або через файл:
```bash
pip install -r requirements.txt
```

---

### 3️⃣ Перевірка `.env` Файлу

Переконайтеся що в `.env` є:

```env
# Supabase Configuration
SUPABASE_URL=https://coguelxapskhyrtedexe.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
SUPABASE_DB_PASSWORD=your_actual_password_here

# Enable Supabase Sync
ENABLE_SUPABASE_SYNC=true
SUPABASE_SYNC_INTERVAL=300
```

---

### 4️⃣ Тестування Підключення

Створіть тестовий файл `test_supabase.py`:

```python
import asyncio
from database.supabase_client import supabase_client

async def test():
    # Перевірка підключення
    is_healthy = await supabase_client.health_check()
    
    if is_healthy:
        print("✅ Supabase connection OK!")
        
        # Тест створення користувача
        test_user = {
            'tg_id': 123456789,
            'username': 'test_user',
            'name': 'Test User',
        }
        
        success = await supabase_client.upsert_user(test_user)
        if success:
            print("✅ Test user created!")
        
        # Читання користувача
        user = await supabase_client.get_user(123456789)
        print(f"📊 User data: {user}")
    else:
        print("❌ Supabase connection failed!")

if __name__ == '__main__':
    asyncio.run(test())
```

Запустіть:
```bash
python test_supabase.py
```

---

### 5️⃣ Запуск Ботів з Синхронізацією

```bash
# Через launcher
python launcher.py

# Або напряму
python bot.py
```

Ви побачите в логах:
```
✅ Supabase sync service started
✅ Initial Supabase sync completed
🔄 Starting full sync to Supabase...
✅ Synced X users to Supabase
✅ Synced Y subscriptions to Supabase
```

---

## 🔄 Як Працює Синхронізація

### Автоматична Синхронізація

**Інтервал:** Кожні 5 хвилин (налаштовується через `SUPABASE_SYNC_INTERVAL`)

**Що синхронізується:**
- 👤 Користувачі (users)
- 💳 Підписки (subscriptions)
- 🔄 Прогрес воронки (funnel_progress)
- 💰 Платежі (payments)

### Схема Роботи

```
┌─────────────┐
│  SQLite DB  │ (Локальна база)
└──────┬──────┘
       │
       │ Sync every 5 min
       ▼
┌─────────────┐
│  Supabase   │ (Хмарна база)
│  PostgreSQL │
└─────────────┘
```

### Переваги:
- ✅ **Резервне копіювання** - дані в хмарі
- ✅ **Аналітика** - легко робити запити через Supabase Dashboard
- ✅ **Масштабованість** - готовність до розширення
- ✅ **Fallback** - якщо локальна БД зламається, є backup

---

## 📊 Моніторинг Синхронізації

### Через Логи

Шукайте в логах:
```
🔄 Starting full sync to Supabase...
✅ Synced 150 users to Supabase
✅ Synced 80 subscriptions to Supabase
✅ Sync complete: 150 users, 80 subscriptions
```

### Через Supabase Dashboard

1. Відкрийте [Table Editor](https://app.supabase.com/project/coguelxapskhyrtedexe/editor)
2. Виберіть таблицю (users, subscriptions, etc.)
3. Перегляньте дані

### Через Launcher

```bash
python launcher.py
# Виберіть [3] Перевірка статусу
```

Побачите:
```
🔗 Supabase:
   ✅ URL: https://coguelxapskhyrtedexe.supabase.co
   ✅ Key: eyJhbGciOiJIUzI...
   ✅ Sync: УВІМКНЕНО
```

---

## ⚙️ Налаштування

### Вимкнути Синхронізацію

В `.env`:
```env
ENABLE_SUPABASE_SYNC=false
```

### Змінити Інтервал Синхронізації

В `.env`:
```env
SUPABASE_SYNC_INTERVAL=600  # 10 хвилин
```

### Ручна Синхронізація

```python
from database.sync_to_supabase import supabase_sync
import asyncio

# Синхронізувати все
await supabase_sync.sync_all()

# Синхронізувати тільки користувачів
await supabase_sync.sync_users()

# Синхронізувати одного користувача
await supabase_sync.sync_single_user(user_id)
```

---

## 🔐 Безпека

### Row Level Security (RLS)

За замовчуванням RLS вимкнено для простоти. Щоб увімкнути:

```sql
-- У Supabase SQL Editor
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE subscriptions ENABLE ROW LEVEL SECURITY;

-- Створіть політики доступу
CREATE POLICY "Allow service role full access" ON users
    FOR ALL USING (auth.role() = 'service_role');
```

### API Keys

- ✅ `Anon Key` - для публічного доступу (обмежений)
- ✅ `Service Role Key` - повний доступ (зберігайте в секреті!)

---

## 🆘 Troubleshooting

### Помилка: "Module 'supabase' not found"

```bash
pip install supabase postgrest psycopg2-binary
```

### Помилка: "Failed to connect to Supabase"

1. Перевірте `SUPABASE_URL` в `.env`
2. Перевірте `SUPABASE_KEY` в `.env`
3. Перевірте інтернет-з'єднання
4. Перевірте статус Supabase: https://status.supabase.com/

### Помилка: "Table does not exist"

Виконайте `supabase_schema.sql` в SQL Editor

### Дані не синхронізуються

1. Перевірте `ENABLE_SUPABASE_SYNC=true` в `.env`
2. Перегляньте логи на помилки
3. Перевірте права доступу в Supabase

---

## 📈 Оптимізація

### Batch Operations

Для великих обсягів даних:

```python
# Sync багато користувачів одночасно
await supabase_client.client.table('users').upsert(
    [user1_data, user2_data, user3_data, ...],
    returning='minimal'
).execute()
```

### Індекси

Переконайтесь що індекси створені (вони є в `supabase_schema.sql`):
- `idx_users_tg_id`
- `idx_subscriptions_user_id`
- тощо

---

## 🎯 Готово!

Тепер ваша система синхронізує всі дані в Supabase автоматично! 🎉

**Корисні посилання:**
- [Supabase Docs](https://supabase.com/docs)
- [Python Client](https://github.com/supabase-community/supabase-py)
- [SQL Reference](https://www.postgresql.org/docs/)
