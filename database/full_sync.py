"""
🔄 ПОВНА СИНХРОНІЗАЦІЯ БАЗ ДАНИХ
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Синхронізація всіх баз даних між собою:
- db.sqlite3 (головна) ⟷ Supabase
- discord_bot.db ⟷ db.sqlite3 ⟷ Supabase
- АВТОМАТИЧНО ВИПРАВЛЯЄ РОЗБІЖНОСТІ
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import logging
import sqlite3
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path
from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

# Імпорт моделей головної БД
from database.models import (
    async_session as main_session, 
    User, UserPayed, UserOrder,
    FunnelProgress, Influencer, InfluencersID
)
from database.supabase_client import supabase_client

logger = logging.getLogger(__name__)


class FullDatabaseSync:
    """Повна синхронізація всіх баз даних"""
    
    def __init__(self):
        self.sync_interval = 60  # 1 хвилина (більш часта синхронізація)
        self.is_running = False
        self._task = None
        
        # Шляхи до баз даних
        self.main_db = Path("db.sqlite3")
        self.discord_db = Path("discord_bot.db")
        
        # Discord database session
        discord_engine = create_async_engine(
            f"sqlite+aiosqlite:///{self.discord_db}",
            echo=False
        )
        self.discord_session = async_sessionmaker(
            discord_engine, 
            expire_on_commit=False
        )
    
    async def start(self):
        """Запустити синхронізацію"""
        if self.is_running:
            logger.warning("⚠️ Синхронізація вже запущена")
            return
        
        self.is_running = True
        self._task = asyncio.create_task(self._sync_loop())
        logger.info("🔄 Повна синхронізація БД запущена")
    
    async def stop(self):
        """Зупинити синхронізацію"""
        self.is_running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("🛑 Синхронізація зупинена")
    
    async def _sync_loop(self):
        """Головний цикл синхронізації"""
        while self.is_running:
            try:
                await self.sync_all()
                await asyncio.sleep(self.sync_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"❌ Помилка циклу синхронізації: {e}")
                await asyncio.sleep(60)
    
    async def sync_all(self):
        """Синхронізувати всі БД"""
        try:
            logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            logger.info("🔄 Початок повної синхронізації")
            logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            
            # 0. АВТОМАТИЧНЕ ВИПРАВЛЕННЯ: створити User для всіх UserPayed
            await self.auto_fix_missing_users()
            
            # 1. Перевірка Supabase
            supabase_available = await supabase_client.health_check()
            if not supabase_available:
                logger.warning("⚠️ Supabase недоступний, синхронізація тільки локально")
            
            # 2. Синхронізація Discord DB → Main DB
            discord_synced = await self.sync_discord_to_main()
            
            # 3. Синхронізація Main DB → Supabase (якщо доступний)
            if supabase_available:
                users_synced = await self.sync_main_to_supabase_users()
                subs_synced = await self.sync_main_to_supabase_subscriptions()
                orders_synced = await self.sync_main_to_supabase_orders()
                funnels_synced = await self.sync_main_to_supabase_funnels()
                influencers_synced = await self.sync_main_to_supabase_influencers()
                
                # 4. Синхронізація Supabase → Main DB (зворотня)
                supabase_synced = await self.sync_supabase_to_main()
            else:
                users_synced = 0
                subs_synced = 0
                orders_synced = 0
                funnels_synced = 0
                influencers_synced = 0
                supabase_synced = 0
            
            logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            logger.info(f"✅ Синхронізація завершена:")
            logger.info(f"   📊 Discord → Main: {discord_synced}")
            if supabase_available:
                logger.info(f"   📤 Main → Supabase:")
                logger.info(f"      • {users_synced} користувачів")
                logger.info(f"      • {subs_synced} підписок")
                logger.info(f"      • {orders_synced} замовлень")
                logger.info(f"      • {funnels_synced} воронок")
                logger.info(f"      • {influencers_synced} інфлюенсерів")
                logger.info(f"   📥 Supabase → Main: {supabase_synced}")
            logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Помилка синхронізації: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def auto_fix_missing_users(self) -> int:
        """
        АВТОМАТИЧНЕ ВИПРАВЛЕННЯ: створює User для всіх UserPayed
        Гарантує що таблиці завжди синхронізовані
        """
        try:
            async with main_session() as session:
                # Отримати всі UserPayed записи
                result = await session.execute(select(UserPayed))
                payed_users = result.scalars().all()
                
                fixed_count = 0
                for payed_user in payed_users:
                    tg_id = payed_user.tg_id
                    
                    # Перевірити чи існує User
                    user_result = await session.execute(
                        select(User).where(User.tg_id == tg_id)
                    )
                    existing_user = user_result.scalar_one_or_none()
                    
                    if not existing_user:
                        # Створити User
                        new_user = User(
                            tg_id=tg_id,
                            user_name="Unknown",
                            date_reg=payed_user.date_start or datetime.utcnow()
                        )
                        session.add(new_user)
                        fixed_count += 1
                        logger.info(f"   🔧 Автоматично створено User для {tg_id}")
                
                if fixed_count > 0:
                    await session.commit()
                    logger.info(f"✅ Автоматично виправлено {fixed_count} записів")
                
                return fixed_count
        except Exception as e:
            logger.error(f"❌ Помилка автоматичного виправлення: {e}")
            return 0
    
    async def sync_discord_to_main(self) -> int:
        """
        Синхронізація користувачів з Discord БД в головну БД
        Discord_bot.db → db.sqlite3
        """
        try:
            if not self.discord_db.exists():
                logger.info("ℹ️ Discord база даних не знайдена, пропускаємо")
                return 0
            
            synced_count = 0
            
            # Читаємо з Discord БД (SQLite напряму для безпеки)
            conn = sqlite3.connect(str(self.discord_db))
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Перевіряємо чи існує таблиця
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='users'"
            )
            if not cursor.fetchone():
                conn.close()
                logger.info("ℹ️ Таблиця users не знайдена в Discord БД")
                return 0
            
            cursor.execute("SELECT * FROM users")
            discord_users = cursor.fetchall()
            conn.close()
            
            if not discord_users:
                logger.info("ℹ️ Немає користувачів в Discord БД")
                return 0
            
            # Записуємо в головну БД
            async with main_session() as session:
                for row in discord_users:
                    try:
                        tg_id = row['tg_id']
                        
                        # Перевіряємо чи існує
                        result = await session.execute(
                            select(User).where(User.tg_id == tg_id)
                        )
                        existing_user = result.scalar_one_or_none()
                        
                        if not existing_user:
                            # Створюємо нового користувача
                            username = row['username'] if 'username' in row.keys() else 'Unknown'
                            new_user = User(
                                tg_id=tg_id,
                                user_name=username,
                                date_reg=datetime.utcnow()
                            )
                            session.add(new_user)
                            synced_count += 1
                            logger.info(f"   ✅ Discord користувач синхронізовано: {tg_id}")
                    
                    except Exception as e:
                        logger.error(f"   ❌ Помилка синхронізації Discord користувача: {e}")
                        continue
                
                await session.commit()
            
            logger.info(f"✅ Discord → Main: синхронізовано {synced_count} користувачів")
            return synced_count
            
        except Exception as e:
            logger.error(f"❌ Помилка синхронізації Discord → Main: {e}")
            return 0
    
    async def sync_main_to_supabase_users(self) -> int:
        """
        Синхронізація користувачів з головної БД в Supabase
        db.sqlite3 → Supabase
        """
        try:
            async with main_session() as session:
                result = await session.execute(select(User))
                users = result.scalars().all()
                
                if not users:
                    logger.info("ℹ️ Немає користувачів для синхронізації")
                    return 0
                
                synced_count = 0
                for user in users:
                    # Відправляємо обидва поля: user_name (username) і name (ім'я)
                    user_data = {
                        'tg_id': user.tg_id,
                        'user_name': user.user_name if hasattr(user, 'user_name') else None,
                        'name': user.user_name if hasattr(user, 'user_name') else 'Unknown',  # Використовуємо username як ім'я якщо немає іншого
                        'date_reg': user.date_reg.isoformat() if user.date_reg else None,
                        'created_at': user.date_reg.isoformat() if user.date_reg else datetime.utcnow().isoformat(),
                        'updated_at': datetime.utcnow().isoformat()
                    }
                    
                    if await supabase_client.upsert_user(user_data):
                        synced_count += 1
                        logger.debug(f"✅ Синхронізовано користувача {user.tg_id}: {user.user_name}")
                    else:
                        logger.warning(f"⚠️ Не вдалося синхронізувати користувача {user.tg_id}")
                
                logger.info(f"✅ Main → Supabase: {synced_count} користувачів")
                return synced_count
                
        except Exception as e:
            logger.error(f"❌ Помилка синхронізації Main → Supabase (users): {e}")
            return 0
    
    async def sync_main_to_supabase_subscriptions(self) -> int:
        """
        Синхронізація підписок з головної БД в Supabase
        db.sqlite3 → Supabase
        """
        try:
            async with main_session() as session:
                result = await session.execute(select(UserPayed))
                subscriptions = result.scalars().all()
                
                synced_count = 0
                for sub in subscriptions:
                    # Перевіряємо чи існує підписка для цього користувача
                    existing = await supabase_client.get_user_subscription(sub.tg_id)
                    
                    # ✅ ПОВНА СИНХРОНІЗАЦІЯ ВСІХ ПОЛІВ
                    sub_data = {
                        'user_id': sub.tg_id,
                        'plan_type': 'standard',
                        'start_date': sub.date_start.isoformat() if sub.date_start else None,
                        'end_date': sub.date_exp.isoformat() if sub.date_exp else None,
                        'price_plan': float(sub.price_plan) if sub.price_plan else 0.0,
                        
                        # 🔗 Посилання на Telegram і Discord
                        'tg_link': sub.tg_link if hasattr(sub, 'tg_link') and sub.tg_link else None,
                        'disc_link': sub.disc_link if hasattr(sub, 'disc_link') and sub.disc_link else None,
                        
                        # 📅 Дати нотифікацій (за 3, 5 та 7 днів до закінчення)
                        'date_notif1': sub.date_notif1.isoformat() if hasattr(sub, 'date_notif1') and sub.date_notif1 else None,
                        'date_notif2': sub.date_notif2.isoformat() if hasattr(sub, 'date_notif2') and sub.date_notif2 else None,
                        'date_notif3': sub.date_notif3.isoformat() if hasattr(sub, 'date_notif3') and sub.date_notif3 else None,
                        
                        # ✅ Статус активності
                        'is_active': datetime.utcnow() < sub.date_exp if sub.date_exp else False,
                        'updated_at': datetime.utcnow().isoformat()
                    }
                    
                    # Якщо підписка існує, додаємо created_at, інакше створюємо нову
                    if existing:
                        sub_data['id'] = existing['id']  # Оновлюємо існуючу
                        sub_data['created_at'] = existing.get('created_at')
                    else:
                        sub_data['created_at'] = sub.date_start.isoformat() if sub.date_start else datetime.utcnow().isoformat()
                    
                    if await supabase_client.upsert_subscription(sub_data):
                        synced_count += 1
                        logger.debug(f"✅ Синхронізовано підписку {sub.tg_id}: {sub.date_exp}")
                
                logger.info(f"✅ Main → Supabase: {synced_count} підписок")
                return synced_count
                
        except Exception as e:
            logger.error(f"❌ Помилка синхронізації Main → Supabase (subs): {e}")
            return 0
    
    async def sync_main_to_supabase_orders(self) -> int:
        """
        Синхронізація замовлень з головної БД в Supabase
        db.sqlite3 → Supabase (user_orders)
        """
        try:
            async with main_session() as session:
                result = await session.execute(select(UserOrder))
                orders = result.scalars().all()
                
                if not orders:
                    logger.debug("ℹ️ Немає замовлень для синхронізації")
                    return 0
                
                synced_count = 0
                for order in orders:
                    # ✅ ПОВНА СИНХРОНІЗАЦІЯ ВСІХ ПОЛІВ ЗАМОВЛЕННЯ
                    order_data = {
                        'tg_id': order.tg_id,
                        'date_reg': order.date_reg.isoformat() if order.date_reg else None,
                        'date_exp': order.date_exp.isoformat() if order.date_exp else None,
                        'price_plan': float(order.price_plan) if order.price_plan else 0.0,
                        'day_plan': order.day_plan if hasattr(order, 'day_plan') and order.day_plan else None,
                        'name': order.name if hasattr(order, 'name') and order.name else None,
                        'email': order.email if hasattr(order, 'email') and order.email else None,
                        'created_at': order.date_reg.isoformat() if order.date_reg else datetime.utcnow().isoformat()
                    }
                    
                    if await supabase_client.upsert_order(order_data):
                        synced_count += 1
                        logger.debug(f"✅ Синхронізовано замовлення {order.tg_id}")
                
                logger.info(f"✅ Main → Supabase: {synced_count} замовлень")
                return synced_count
                
        except Exception as e:
            logger.error(f"❌ Помилка синхронізації Main → Supabase (orders): {e}")
            return 0
    
    async def sync_main_to_supabase_funnels(self) -> int:
        """
        Синхронізація прогресу воронок з головної БД в Supabase
        db.sqlite3 → Supabase (funnel_progress)
        """
        try:
            async with main_session() as session:
                result = await session.execute(select(FunnelProgress))
                funnels = result.scalars().all()
                
                if not funnels:
                    logger.debug("ℹ️ Немає прогресу воронок для синхронізації")
                    return 0
                
                synced_count = 0
                for funnel in funnels:
                    # ПЕРЕВІРКА: чи існує користувач спочатку
                    user_exists = await session.scalar(
                        select(User).where(User.tg_id == funnel.tg_id)
                    )
                    
                    if not user_exists:
                        # Створюємо користувача якщо його немає
                        new_user = User(
                            tg_id=funnel.tg_id,
                            user_name="Unknown",
                            date_reg=datetime.utcnow()
                        )
                        session.add(new_user)
                        await session.flush()
                        logger.info(f"✅ Створено користувача {funnel.tg_id} для воронки")
                        
                        # Синхронізуємо в Supabase
                        user_data = {
                            'tg_id': funnel.tg_id,
                            'user_name': 'Unknown',
                            'name': 'Unknown',
                            'date_reg': datetime.utcnow().isoformat(),
                            'created_at': datetime.utcnow().isoformat(),
                            'updated_at': datetime.utcnow().isoformat()
                        }
                        await supabase_client.upsert_user(user_data)
                    
                    # Тепер синхронізуємо воронку
                    try:
                        data_dict = json.loads(funnel.data) if funnel.data else {}
                        if await supabase_client.save_funnel_progress(funnel.tg_id, funnel.stage, data_dict):
                            synced_count += 1
                    except json.JSONDecodeError:
                        logger.error(f"❌ Невалідний JSON для воронки {funnel.tg_id}")
                
                await session.commit()
                logger.info(f"✅ Main → Supabase: {synced_count} воронок")
                return synced_count
                
        except Exception as e:
            logger.error(f"❌ Помилка синхронізації Main → Supabase (funnels): {e}")
            return 0
    
    async def sync_main_to_supabase_influencers(self) -> int:
        """
        Синхронізація інфлюенсерів з головної БД в Supabase
        db.sqlite3 → Supabase (influencers)
        """
        try:
            async with main_session() as session:
                # Синхронізуємо Influencer
                result = await session.execute(select(Influencer))
                influencers = result.scalars().all()
                
                # Синхронізуємо InfluencersID
                result_ids = await session.execute(select(InfluencersID))
                influencer_ids = result_ids.scalars().all()
                
                synced_count = 0
                
                # Синхронізація Influencer (основна таблиця)
                for inf in influencers:
                    inf_data = {
                        'tg_id': inf.tg_id,
                        'promo_code': inf.promo if hasattr(inf, 'promo') else None,
                        'created_at': datetime.utcnow().isoformat()
                    }
                    
                    if await supabase_client.upsert_influencer(inf_data):
                        synced_count += 1
                
                # Синхронізація InfluencersID (зв'язок користувачів з промокодами)
                for inf_id in influencer_ids:
                    inf_id_data = {
                        'tg_id': inf_id.tg_id,
                        'promo_code': inf_id.promo_code if hasattr(inf_id, 'promo_code') else None,
                        'created_at': datetime.utcnow().isoformat()
                    }
                    
                    if await supabase_client.upsert_influencer_id(inf_id_data):
                        synced_count += 1
                
                logger.info(f"✅ Main → Supabase: {synced_count} інфлюенсерів")
                return synced_count
                
        except Exception as e:
            logger.error(f"❌ Помилка синхронізації Main → Supabase (influencers): {e}")
            return 0
    
    async def sync_supabase_to_main(self) -> int:
        """
        Зворотня синхронізація з Supabase в головну БД
        Supabase → db.sqlite3
        """
        try:
            # Отримуємо всіх користувачів з Supabase
            supabase_users = await supabase_client.get_all_users()
            if not supabase_users:
                logger.info("ℹ️ Немає користувачів в Supabase для зворотньої синхронізації")
                return 0
            
            synced_count = 0
            async with main_session() as session:
                for user_data in supabase_users:
                    try:
                        tg_id = user_data.get('tg_id')
                        if not tg_id:
                            continue
                        
                        # Перевіряємо чи існує
                        result = await session.execute(
                            select(User).where(User.tg_id == tg_id)
                        )
                        existing_user = result.scalar_one_or_none()
                        
                        if not existing_user:
                            # Створюємо нового користувача з Supabase
                            new_user = User(
                                tg_id=tg_id,
                                user_name=user_data.get('username', 'Unknown'),
                                date_reg=datetime.fromisoformat(
                                    user_data['created_at']
                                ) if user_data.get('created_at') else datetime.utcnow()
                            )
                            session.add(new_user)
                            synced_count += 1
                            logger.info(f"   ✅ Supabase користувач синхронізовано: {tg_id}")
                        else:
                            # Оновлюємо існуючого
                            if user_data.get('username'):
                                existing_user.user_name = user_data['username']
                                synced_count += 1
                    
                    except Exception as e:
                        logger.error(f"   ❌ Помилка синхронізації Supabase користувача: {e}")
                        continue
                
                await session.commit()
            
            logger.info(f"✅ Supabase → Main: синхронізовано {synced_count} користувачів")
            return synced_count
            
        except Exception as e:
            logger.error(f"❌ Помилка синхронізації Supabase → Main: {e}")
            return 0
    
    async def manual_sync(self):
        """Ручна синхронізація (викликається з адмін панелі)"""
        logger.info("🔄 Запущено ручну синхронізацію")
        await self.sync_all()
    
    async def get_sync_status(self) -> Dict[str, Any]:
        """Отримати статус синхронізації"""
        try:
            # Рахуємо записи в кожній БД
            async with main_session() as session:
                users_result = await session.execute(select(User))
                main_users = len(users_result.scalars().all())
                
                subs_result = await session.execute(select(UserPayed))
                main_subs = len(subs_result.scalars().all())
            
            # Discord DB
            discord_users = 0
            if self.discord_db.exists():
                conn = sqlite3.connect(str(self.discord_db))
                cursor = conn.cursor()
                try:
                    cursor.execute("SELECT COUNT(*) FROM users")
                    discord_users = cursor.fetchone()[0]
                except:
                    pass
                conn.close()
            
            # Supabase
            supabase_users_list = await supabase_client.get_all_users()
            supabase_users = len(supabase_users_list) if supabase_users_list else 0
            
            return {
                'is_running': self.is_running,
                'interval': self.sync_interval,
                'databases': {
                    'main': {
                        'users': main_users,
                        'subscriptions': main_subs
                    },
                    'discord': {
                        'users': discord_users
                    },
                    'supabase': {
                        'users': supabase_users
                    }
                }
            }
        except Exception as e:
            logger.error(f"❌ Помилка отримання статусу: {e}")
            return {'error': str(e)}


# Singleton instance
full_sync = FullDatabaseSync()
