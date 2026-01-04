"""
🧪 ТЕСТ ПОВНОЇ СИНХРОНІЗАЦІЇ БАЗ ДАНИХ
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Тестування синхронізації всіх баз даних
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import logging
from database.full_sync import full_sync

# Налаштування логування
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

async def test_sync():
    """Тестування синхронізації"""
    print("\n" + "=" * 60)
    print("🧪 ТЕСТ ПОВНОЇ СИНХРОНІЗАЦІЇ БАЗ ДАНИХ")
    print("=" * 60 + "\n")
    
    # 1. Перевірка статусу перед синхронізацією
    print("📊 Отримання статусу перед синхронізацією...")
    status_before = await full_sync.get_sync_status()
    
    print("\n📋 Стан баз даних ДО синхронізації:")
    print(f"   Головна БД:")
    print(f"      👤 Користувачів: {status_before['databases']['main']['users']}")
    print(f"      💳 Підписок: {status_before['databases']['main']['subscriptions']}")
    print(f"   Discord БД:")
    print(f"      👤 Користувачів: {status_before['databases']['discord']['users']}")
    print(f"   Supabase:")
    print(f"      👤 Користувачів: {status_before['databases']['supabase']['users']}")
    
    # 2. Виконання синхронізації
    print("\n" + "=" * 60)
    print("🔄 ЗАПУСК СИНХРОНІЗАЦІЇ...")
    print("=" * 60 + "\n")
    
    await full_sync.sync_all()
    
    # 3. Перевірка статусу після синхронізації
    print("\n" + "=" * 60)
    print("📊 Отримання статусу після синхронізації...")
    status_after = await full_sync.get_sync_status()
    
    print("\n📋 Стан баз даних ПІСЛЯ синхронізації:")
    print(f"   Головна БД:")
    print(f"      👤 Користувачів: {status_after['databases']['main']['users']}")
    print(f"      💳 Підписок: {status_after['databases']['main']['subscriptions']}")
    print(f"   Discord БД:")
    print(f"      👤 Користувачів: {status_after['databases']['discord']['users']}")
    print(f"   Supabase:")
    print(f"      👤 Користувачів: {status_after['databases']['supabase']['users']}")
    
    # 4. Порівняння результатів
    print("\n" + "=" * 60)
    print("📈 ЗМІНИ:")
    print("=" * 60)
    
    main_diff = status_after['databases']['main']['users'] - status_before['databases']['main']['users']
    subs_diff = status_after['databases']['main']['subscriptions'] - status_before['databases']['main']['subscriptions']
    discord_diff = status_after['databases']['discord']['users'] - status_before['databases']['discord']['users']
    supabase_diff = status_after['databases']['supabase']['users'] - status_before['databases']['supabase']['users']
    
    print(f"   Головна БД: {'+' if main_diff >= 0 else ''}{main_diff} користувачів")
    print(f"   Підписки: {'+' if subs_diff >= 0 else ''}{subs_diff}")
    print(f"   Discord БД: {'+' if discord_diff >= 0 else ''}{discord_diff} користувачів")
    print(f"   Supabase: {'+' if supabase_diff >= 0 else ''}{supabase_diff} користувачів")
    
    # 5. Результат
    print("\n" + "=" * 60)
    if status_after['databases']['main']['users'] == status_after['databases']['supabase']['users']:
        print("✅ СИНХРОНІЗАЦІЯ УСПІШНА!")
        print("   Головна БД та Supabase містять однакову кількість користувачів")
    else:
        print("⚠️ УВАГА: Розбіжність між базами даних")
        print(f"   Головна: {status_after['databases']['main']['users']}")
        print(f"   Supabase: {status_after['databases']['supabase']['users']}")
    print("=" * 60 + "\n")

if __name__ == "__main__":
    asyncio.run(test_sync())
