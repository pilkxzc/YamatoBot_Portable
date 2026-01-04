"""
Перевірка бази даних на Desktop та копіювання користувачів
"""
import sqlite3
import shutil
from pathlib import Path

desktop_db = Path("C:/Users/gerbe/Desktop/YamatoBot_Portable/db.sqlite3")
current_db = Path("db.sqlite3")

print("=" * 60)
print("ПЕРЕВІРКА БАЗ ДАНИХ")
print("=" * 60)

# Перевірка Desktop DB
if desktop_db.exists():
    print(f"\n✅ Знайдено базу на Desktop: {desktop_db}")
    conn = sqlite3.connect(str(desktop_db))
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM funnel_progress")
    funnel_count = cursor.fetchone()[0]
    print(f"📊 Записів у funnel_progress: {funnel_count}")
    
    cursor.execute("SELECT COUNT(*) FROM users")
    users_count = cursor.fetchone()[0]
    print(f"👥 Користувачів у users: {users_count}")
    
    if funnel_count > 0:
        cursor.execute("SELECT tg_id FROM funnel_progress")
        funnels = cursor.fetchall()
        print(f"\n📋 User IDs в funnel_progress:")
        for f in funnels[:20]:
            print(f"   • {f[0]}")
        if len(funnels) > 20:
            print(f"   ... та ще {len(funnels) - 20}")
    
    conn.close()
else:
    print(f"\n❌ База на Desktop не знайдена: {desktop_db}")

# Перевірка поточної DB
print(f"\n" + "=" * 60)
print(f"ПОТОЧНА БАЗА: {current_db}")
print("=" * 60)

conn = sqlite3.connect(str(current_db))
cursor = conn.cursor()

cursor.execute("SELECT COUNT(*) FROM funnel_progress")
funnel_count = cursor.fetchone()[0]
print(f"📊 Записів у funnel_progress: {funnel_count}")

cursor.execute("SELECT COUNT(*) FROM users")
users_count = cursor.fetchone()[0]
print(f"👥 Користувачів у users: {users_count}")

conn.close()

# Питання про копіювання
if desktop_db.exists():
    print(f"\n" + "=" * 60)
    print("ОПЦІЇ:")
    print("=" * 60)
    print("1. Скопіювати базу з Desktop сюди (замінить поточну)")
    print("2. Показати детальну інформацію")
    print("3. Нічого не робити")
