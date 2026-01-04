import asyncio
import sys
sys.path.insert(0, 'yamatopay')
from database.models import async_session, UserPayed, User
from sqlalchemy import select

async def check_all():
    print("🔍 Перевірка всіх записів для користувача 7595525097\n")
    
    async with async_session() as session:
        # Перевіряємо UserPayed
        result = await session.execute(
            select(UserPayed).where(UserPayed.tg_id == 7595525097)
        )
        payed = result.scalar_one_or_none()
        
        if payed:
            print("[OK] Знайдено в UserPayed:")
            print(f"   ID: {payed.id}")
            print(f"   TG ID: {payed.tg_id}")
            print(f"   Дата початку: {payed.date_start}")
            print(f"   Дата закінчення: {payed.date_exp}")
            print(f"   Ціна: ${payed.price_plan}")
            print(f"   TG Link: {payed.tg_link}")
            print(f"   Discord Link: {payed.disc_link}")
        else:
            print("[ERROR] НЕ знайдено в UserPayed")
        
        print("\n" + "="*50 + "\n")
        
        # Перевіряємо всі записи UserPayed
        result_all = await session.execute(select(UserPayed))
        all_payed = result_all.scalars().all()
        print(f"[STATS] Всього записів в UserPayed: {len(all_payed)}")
        for user in all_payed:
            print(f"   • TG ID: {user.tg_id}, Закінчується: {user.date_exp}")

asyncio.run(check_all())
