"""
🔄 SYNC TO SUPABASE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Синхронізація даних з SQLite → Supabase
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, Any, List
from sqlalchemy import select
from database.models import async_session, User, Subscription
from database.supabase_client import supabase_client

logger = logging.getLogger(__name__)


class SupabaseSync:
    """Синхронізація даних між SQLite та Supabase"""
    
    def __init__(self):
        self.sync_interval = 300  # 5 хвилин
        self.is_running = False
        self._task = None
    
    async def start(self):
        """Запустити синхронізацію"""
        if self.is_running:
            logger.warning("⚠️ Sync already running")
            return
        
        self.is_running = True
        self._task = asyncio.create_task(self._sync_loop())
        logger.info("🔄 Supabase sync started")
    
    async def stop(self):
        """Зупинити синхронізацію"""
        self.is_running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("🛑 Supabase sync stopped")
    
    async def _sync_loop(self):
        """Головний цикл синхронізації"""
        while self.is_running:
            try:
                await self.sync_all()
                await asyncio.sleep(self.sync_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"❌ Sync loop error: {e}")
                await asyncio.sleep(60)  # Retry after 1 minute
    
    async def sync_all(self):
        """Синхронізувати всі дані"""
        try:
            logger.info("🔄 Starting full sync to Supabase...")
            
            # Перевірка підключення
            if not await supabase_client.health_check():
                logger.error("❌ Supabase health check failed, skipping sync")
                return
            
            # Синхронізація користувачів
            users_synced = await self.sync_users()
            
            # Синхронізація підписок
            subscriptions_synced = await self.sync_subscriptions()
            
            logger.info(f"✅ Sync complete: {users_synced} users, {subscriptions_synced} subscriptions")
            
        except Exception as e:
            logger.error(f"❌ Sync error: {e}")
    
    async def sync_users(self) -> int:
        """Синхронізувати користувачів"""
        try:
            async with async_session() as session:
                result = await session.execute(select(User))
                users = result.scalars().all()
                
                synced_count = 0
                for user in users:
                    user_data = {
                        'tg_id': user.tg_id,
                        'username': user.username,
                        'email': user.email,
                        'name': user.name,
                        'created_at': user.created_at.isoformat() if user.created_at else None,
                        'updated_at': datetime.utcnow().isoformat()
                    }
                    
                    if await supabase_client.upsert_user(user_data):
                        synced_count += 1
                
                logger.info(f"✅ Synced {synced_count} users to Supabase")
                return synced_count
                
        except Exception as e:
            logger.error(f"❌ Failed to sync users: {e}")
            return 0
    
    async def sync_subscriptions(self) -> int:
        """Синхронізувати підписки"""
        try:
            async with async_session() as session:
                result = await session.execute(select(Subscription))
                subscriptions = result.scalars().all()
                
                synced_count = 0
                for sub in subscriptions:
                    sub_data = {
                        'user_id': sub.user_id,
                        'plan_type': sub.plan_type if hasattr(sub, 'plan_type') else 'standard',
                        'start_date': sub.start_date.isoformat() if hasattr(sub, 'start_date') and sub.start_date else None,
                        'end_date': sub.end_date.isoformat() if hasattr(sub, 'end_date') and sub.end_date else None,
                        'is_active': sub.is_active if hasattr(sub, 'is_active') else True,
                        'created_at': sub.created_at.isoformat() if hasattr(sub, 'created_at') and sub.created_at else None,
                        'updated_at': datetime.utcnow().isoformat()
                    }
                    
                    if await supabase_client.upsert_subscription(sub_data):
                        synced_count += 1
                
                logger.info(f"✅ Synced {synced_count} subscriptions to Supabase")
                return synced_count
                
        except Exception as e:
            logger.error(f"❌ Failed to sync subscriptions: {e}")
            return 0
    
    async def sync_single_user(self, tg_id: int) -> bool:
        """Синхронізувати одного користувача"""
        try:
            async with async_session() as session:
                result = await session.execute(
                    select(User).where(User.tg_id == tg_id)
                )
                user = result.scalar_one_or_none()
                
                if not user:
                    logger.warning(f"⚠️ User {tg_id} not found in SQLite")
                    return False
                
                user_data = {
                    'tg_id': user.tg_id,
                    'username': user.username,
                    'email': user.email,
                    'name': user.name,
                    'created_at': user.created_at.isoformat() if user.created_at else None,
                    'updated_at': datetime.utcnow().isoformat()
                }
                
                success = await supabase_client.upsert_user(user_data)
                if success:
                    logger.info(f"✅ User {tg_id} synced to Supabase")
                
                return success
                
        except Exception as e:
            logger.error(f"❌ Failed to sync user {tg_id}: {e}")
            return False


# Singleton instance
supabase_sync = SupabaseSync()
