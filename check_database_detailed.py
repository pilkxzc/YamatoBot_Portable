import sqlite3
import sys

# Перевірка головної бази даних
print("=" * 60)
print("ПЕРЕВІРКА БАЗИ ДАНИХ db.sqlite3")
print("=" * 60)

conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Отримати всі таблиці
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]

print(f"\n📋 Таблиці в базі: {len(tables)}")
for table in tables:
    print(f"  - {table}")

# Перевірити кожну таблицю
print("\n📊 КІЛЬКІСТЬ ЗАПИСІВ:")
for table in tables:
    if table.startswith('sqlite_'):
        continue
    try:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"\n{table}: {count} записів")
        
        if count > 0 and count < 10:
            # Показати структуру
            cursor.execute(f"PRAGMA table_info({table})")
            columns = [col[1] for col in cursor.fetchall()]
            print(f"  Колонки: {', '.join(columns)}")
            
            # Показати дані
            cursor.execute(f"SELECT * FROM {table} LIMIT 3")
            rows = cursor.fetchall()
            for row in rows:
                print(f"  Запис: {row}")
    except Exception as e:
        print(f"{table}: ПОМИЛКА - {e}")

# Перевірити конкретні таблиці для користувачів
print("\n" + "=" * 60)
print("ПЕРЕВІРКА КОРИСТУВАЧІВ")
print("=" * 60)

try:
    cursor.execute("SELECT COUNT(*) FROM users")
    users_count = cursor.fetchone()[0]
    print(f"\n👥 users: {users_count}")
    
    if users_count > 0:
        cursor.execute("SELECT tg_id, user_name, date_reg FROM users LIMIT 5")
        for row in cursor.fetchall():
            print(f"  - ID: {row[0]}, Name: {row[1]}, Date: {row[2]}")
except Exception as e:
    print(f"❌ Таблиця users: {e}")

try:
    cursor.execute("SELECT COUNT(*) FROM userpayed")
    payed_count = cursor.fetchone()[0]
    print(f"\n💳 userpayed: {payed_count}")
    
    if payed_count > 0:
        cursor.execute("SELECT tg_id, date_start, date_exp, tg_link, disc_link FROM userpayed LIMIT 5")
        for row in cursor.fetchall():
            print(f"  - ID: {row[0]}, Start: {row[1]}, Exp: {row[2]}")
            print(f"    TG: {row[3][:50] if row[3] else 'None'}...")
            print(f"    Discord: {row[4][:50] if row[4] else 'None'}...")
except Exception as e:
    print(f"❌ Таблиця userpayed: {e}")

try:
    cursor.execute("SELECT COUNT(*) FROM userorder")
    order_count = cursor.fetchone()[0]
    print(f"\n📦 userorder: {order_count}")
    
    if order_count > 0:
        cursor.execute("SELECT tg_id, name, email, day_plan FROM userorder LIMIT 5")
        for row in cursor.fetchall():
            print(f"  - ID: {row[0]}, Name: {row[1]}, Email: {row[2]}, Days: {row[3]}")
except Exception as e:
    print(f"❌ Таблиця userorder: {e}")

conn.close()

print("\n" + "=" * 60)
print("✅ ПЕРЕВІРКА ЗАВЕРШЕНА")
print("=" * 60)
