"""
Міграція користувачів з funnel_progress в users та синхронізація з Supabase
"""
import asyncio
from datetime import datetime
from database.models import User, FunnelProgress, async_session
from database.supabase_client import SupabaseClient
from sqlalchemy import select, func

async def migrate_funnel_users():
    """Створює записи User для всіх користувачів з FunnelProgress"""
    
    print("=" * 60)
    print("МІГРАЦІЯ КОРИСТУВАЧІВ З FUNNEL_PROGRESS")
    print("=" * 60)
    
    async with async_session() as session:
        try:
            # Отримуємо всіх користувачів з funnel_progress
            result = await session.execute(select(FunnelProgress))
            funnels = result.scalars().all()
            print(f"\n📊 Знайдено записів у funnel_progress: {len(funnels)}")
            
            # Отримуємо існуючих користувачів
            result_users = await session.execute(select(User))
            existing_users = result_users.scalars().all()
            existing_ids = {user.tg_id for user in existing_users}
            print(f"👥 Існуючих користувачів у таблиці users: {len(existing_users)}")
            
            # Знаходимо користувачів, яких немає в users
            missing_users = []
            for funnel in funnels:
                if funnel.tg_id not in existing_ids:
                    missing_users.append(funnel.tg_id)
            
            print(f"\n⚠️  Користувачів без запису в users: {len(missing_users)}")
            
            if not missing_users:
                print("\n✅ Всі користувачі вже є в таблиці users!")
                # Все одно виводимо статистику
            else:
                # Створюємо записи User для відсутніх користувачів
                print("\n🔧 Створюю записи User...")
                created_count = 0
                
                for tg_id in missing_users:
                    # Перевіряємо, чи не існує вже
                    result_check = await session.execute(
                        select(User).where(User.tg_id == tg_id)
                    )
                    existing = result_check.scalar_one_or_none()
                    if existing:
                        continue
                    
                    # Створюємо новий запис
                    new_user = User(
                        tg_id=tg_id,
                        user_name=f"user_{tg_id}",  # Базове ім'я
                        date_reg=datetime.now()
                    )
                    session.add(new_user)
                    created_count += 1
                    print(f"   ✅ Створено User для tg_id: {tg_id}")
                
                # Зберігаємо зміни
                await session.commit()
                print(f"\n✅ Створено {created_count} нових записів User")
                
                # Синхронізація з Supabase
                print("\n" + "=" * 60)
                print("СИНХРОНІЗАЦІЯ З SUPABASE")
                print("=" * 60)
                
                supabase = SupabaseClient()
                synced_count = 0
                
                for tg_id in missing_users:
                    result_user = await session.execute(
                        select(User).where(User.tg_id == tg_id)
                    )
                    user = result_user.scalar_one_or_none()
                    if user:
                        user_data = {
                            'tg_id': user.tg_id,
                            'user_name': user.user_name,
                            'name': user.user_name,
                            'date_reg': user.date_reg.isoformat() if user.date_reg else None,
                            'created_at': datetime.now().isoformat(),
                            'updated_at': datetime.now().isoformat()
                        }
                        
                        success = supabase.upsert_user(user_data)
                        if success:
                            synced_count += 1
                            print(f"   ✅ Синхронізовано з Supabase: {tg_id}")
                        else:
                            print(f"   ❌ Помилка синхронізації: {tg_id}")
                
                print(f"\n✅ Синхронізовано з Supabase: {synced_count} користувачів")
            
            # Фінальна статистика
            print("\n" + "=" * 60)
            print("ФІНАЛЬНА СТАТИСТИКА")
            print("=" * 60)
            
            result_count_users = await session.execute(select(func.count()).select_from(User))
            total_users = result_count_users.scalar()
            
            result_count_funnels = await session.execute(select(func.count()).select_from(FunnelProgress))
            total_funnels = result_count_funnels.scalar()
            
            print(f"👥 Всього користувачів у таблиці users: {total_users}")
            print(f"📊 Всього записів у funnel_progress: {total_funnels}")
            print(f"✅ Співвідношення: {total_users}/{total_funnels}")
            
            if total_users >= total_funnels:
                print("\n✅ ВСІ КОРИСТУВАЧІ З ВОРОНКИ МАЮТЬ ЗАПИСИ В USERS!")
            else:
                print(f"\n⚠️  Ще {total_funnels - total_users} користувачів потребують міграції")
            
        except Exception as e:
            print(f"\n❌ ПОМИЛКА: {e}")
            import traceback
            traceback.print_exc()
            await session.rollback()

if __name__ == "__main__":
    asyncio.run(migrate_funnel_users())
