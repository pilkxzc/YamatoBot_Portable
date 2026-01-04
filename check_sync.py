"""
Check SQLite database and sync to Supabase
"""
import sqlite3
import asyncio
from database.models import async_session, User, UserPayed
from database.supabase_client import supabase_client
from sqlalchemy import select

async def check_and_sync():
    """Check local database and sync to Supabase"""
    
    # Check SQLite
    print("=" * 60)
    print("📊 ПЕРЕВІРКА ЛОКАЛЬНОЇ БАЗИ ДАНИХ (SQLite)")
    print("=" * 60)
    
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()
    
    # Get all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    print(f"\n📋 Таблиці в базі: {tables}\n")
    
    # Check each table
    for table in tables:
        try:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            print(f"   {table}: {count} записів")
            
            if count > 0 and count < 10:
                # Show sample data
                cursor.execute(f"SELECT * FROM {table} LIMIT 3")
                rows = cursor.fetchall()
                cursor.execute(f"PRAGMA table_info({table})")
                columns = [col[1] for col in cursor.fetchall()]
                print(f"      Колонки: {', '.join(columns)}")
                
        except Exception as e:
            print(f"   {table}: помилка - {e}")
    
    conn.close()
    
    # Check Supabase connection
    print("\n" + "=" * 60)
    print("🌐 ПЕРЕВІРКА ПІДКЛЮЧЕННЯ ДО SUPABASE")
    print("=" * 60)
    
    if await supabase_client.health_check():
        print("✅ Підключення до Supabase: OK")
    else:
        print("❌ Підключення до Supabase: FAILED")
        return
    
    # Sync using SQLAlchemy models
    print("\n" + "=" * 60)
    print("🔄 СИНХРОНІЗАЦІЯ З SUPABASE")
    print("=" * 60)
    
    try:
        async with async_session() as session:
            # Sync Users
            result = await session.execute(select(User))
            users = result.scalars().all()
            print(f"\n👥 Користувачів в SQLite (через ORM): {len(users)}")
            
            if users:
                print("📤 Синхронізація користувачів...")
                synced = 0
                for user in users:
                    user_data = {
                        'tg_id': user.tg_id,
                        'username': user.username,
                        'email': user.email,
                        'name': user.name,
                        'created_at': user.created_at.isoformat() if user.created_at else None,
                    }
                    if await supabase_client.upsert_user(user_data):
                        synced += 1
                        print(f"   ✅ {user.name or 'User'} ({user.tg_id})")
                
                print(f"\n✅ Синхронізовано {synced}/{len(users)} користувачів")
            else:
                print("⚠️ Немає користувачів для синхронізації")
            
            # Sync Subscriptions
            result = await session.execute(select(UserPayed))
            subscriptions = result.scalars().all()
            print(f"\n💳 Підписок в SQLite (через ORM): {len(subscriptions)}")
            
            if subscriptions:
                print("📤 Синхронізація підписок...")
                synced = 0
                for sub in subscriptions:
                    sub_data = {
                        'user_id': sub.tg_id,
                        'plan_type': 'standard',
                        'start_date': sub.date_start.isoformat() if sub.date_start else None,
                        'end_date': sub.date_exp.isoformat() if sub.date_exp else None,
                        'is_active': True,
                    }
                    if await supabase_client.upsert_subscription(sub_data):
                        synced += 1
                        print(f"   ✅ Підписка для користувача {sub.tg_id}")
                
                print(f"\n✅ Синхронізовано {synced}/{len(subscriptions)} підписок")
            else:
                print("⚠️ Немає підписок для синхронізації")
    
    except Exception as e:
        print(f"\n❌ Помилка синхронізації: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("✅ ПЕРЕВІРКА ЗАВЕРШЕНА")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(check_and_sync())
