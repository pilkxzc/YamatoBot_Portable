"""
Перевірка даних у Supabase
"""

import asyncio
from database.supabase_client import supabase_client

async def main():
    print("=" * 60)
    print("ПЕРЕВІРКА SUPABASE")
    print("=" * 60)
    
    # Перевірка доступності
    if not supabase_client.is_available():
        print("❌ Supabase недоступний")
        return
    
    print("✅ Supabase доступний\n")
    
    # Отримати всіх користувачів
    users = await supabase_client.get_all_users()
    print(f"👥 КОРИСТУВАЧІВ: {len(users)}")
    for user in users:
        print(f"  • ID: {user.get('tg_id')}, Name: {user.get('name')}, Username: {user.get('user_name')}")
    print()
    
    # Перевірити підписки
    print("💳 ПІДПИСКИ:")
    for user in users:
        sub = await supabase_client.get_user_subscription(user.get('tg_id'))
        if sub:
            print(f"  • User {user.get('tg_id')}:")
            print(f"    - Active: {sub.get('is_active')}")
            print(f"    - End: {sub.get('end_date')}")
            print(f"    - TG Link: {sub.get('tg_link', 'N/A')}")
            print(f"    - Discord: {sub.get('disc_link', 'N/A')}")
    print()
    
    # Перевірити воронки
    print("🔄 ВОРОНКИ:")
    try:
        result = await asyncio.to_thread(
            lambda: supabase_client.client.table('funnel_progress').select('*').execute()
        )
        funnels = result.data if result.data else []
        print(f"  Всього: {len(funnels)}")
        for funnel in funnels:
            print(f"  • User {funnel.get('tg_id')}: Stage={funnel.get('stage')}")
    except Exception as e:
        print(f"  ❌ Помилка: {e}")
    
    print("\n" + "=" * 60)
    print("✅ ПЕРЕВІРКА ЗАВЕРШЕНА")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
