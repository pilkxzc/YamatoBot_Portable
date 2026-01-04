"""
🔧 ВИПРАВЛЕННЯ ІСНУЮЧИХ ЗАПИСІВ У БД
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Створює записи в таблиці User для всіх користувачів
які є в UserPayed але відсутні в User
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
from database.models import async_session, User, UserPayed
from sqlalchemy import select
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def fix_missing_users():
    """Створює записи User для всіх UserPayed записів"""
    print("\n" + "=" * 60)
    print("🔧 ВИПРАВЛЕННЯ БАЗИ ДАНИХ")
    print("=" * 60 + "\n")
    
    async with async_session() as session:
        # 1. Отримати всіх користувачів з UserPayed
        result = await session.execute(select(UserPayed))
        payed_users = result.scalars().all()
        
        print(f"📊 Знайдено {len(payed_users)} підписок у таблиці UserPayed")
        
        if not payed_users:
            print("✅ Немає записів для обробки")
            return
        
        # 2. Перевірити кожного користувача
        fixed_count = 0
        already_exists = 0
        
        for payed_user in payed_users:
            tg_id = payed_user.tg_id
            
            # Перевірити чи існує в User
            user_result = await session.execute(
                select(User).where(User.tg_id == tg_id)
            )
            existing_user = user_result.scalar_one_or_none()
            
            if not existing_user:
                # Створити запис у User
                new_user = User(
                    tg_id=tg_id,
                    user_name="Unknown",  # Буде оновлено при /start
                    date_reg=payed_user.date_start or datetime.now()
                )
                session.add(new_user)
                fixed_count += 1
                print(f"✅ Створено запис User для {tg_id}")
            else:
                already_exists += 1
                print(f"ℹ️  Користувач {tg_id} вже існує в таблиці User")
        
        # 3. Зберегти зміни
        if fixed_count > 0:
            await session.commit()
            print(f"\n✅ Створено {fixed_count} нових записів")
        
        print(f"ℹ️  Вже існувало: {already_exists}")
        
        # 4. Перевірка результату
        print("\n" + "=" * 60)
        print("📊 ПЕРЕВІРКА РЕЗУЛЬТАТУ")
        print("=" * 60 + "\n")
        
        user_result = await session.execute(select(User))
        all_users = user_result.scalars().all()
        print(f"👥 Всього користувачів у таблиці User: {len(all_users)}")
        
        payed_result = await session.execute(select(UserPayed))
        all_payed = payed_result.scalars().all()
        print(f"💳 Всього підписок у таблиці UserPayed: {len(all_payed)}")
        
        if len(all_users) == len(all_payed):
            print("\n✅ БАЗА ДАНИХ ВИПРАВЛЕНА!")
            print("   Кількість користувачів співпадає з кількістю підписок")
        else:
            print("\n⚠️  УВАГА: Розбіжність в кількості записів")
            print(f"   User: {len(all_users)}, UserPayed: {len(all_payed)}")

async def main():
    await fix_missing_users()
    
    print("\n" + "=" * 60)
    print("✅ ВИПРАВЛЕННЯ ЗАВЕРШЕНО")
    print("=" * 60 + "\n")

if __name__ == "__main__":
    asyncio.run(main())
