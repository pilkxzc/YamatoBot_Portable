"""
[SYNC] SYNC TO SUPABASE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Синхронізація даних з SQLite → Supabase
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, Any, List
from sqlalchemy import select
from database.models import async_session, User, UserPayed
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
            logger.warning("[WARNING] Sync already running")
            return
        
        self.is_running = True
        self._task = asyncio.create_task(self._sync_loop())
        logger.info("[SYNC] Supabase sync started")
    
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
                logger.error(f"[ERROR] Sync loop error: {e}")
                await asyncio.sleep(60)  # Retry after 1 minute
    
    async def sync_all(self):
        """Синхронізувати всі дані"""
        try:
            logger.info("[SYNC] Starting full sync to Supabase...")
            
            # Перевірка підключення
            if not await supabase_client.health_check():
                logger.error("[ERROR] Supabase health check failed, skipping sync")
                return
            
            # Синхронізація користувачів
            users_synced = await self.sync_users()
            
            # Синхронізація підписок
            subscriptions_synced = await self.sync_subscriptions()
            
            logger.info(f"[OK] Sync complete: {users_synced} users, {subscriptions_synced} subscriptions")
            
        except Exception as e:
            logger.error(f"[ERROR] Sync error: {e}")
    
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
                
                logger.info(f"[OK] Synced {synced_count} users to Supabase")
                return synced_count
                
        except Exception as e:
            logger.error(f"[ERROR] Failed to sync users: {e}")
            return 0
    
    async def sync_subscriptions(self) -> int:
        """Синхронізувати підписки"""
        try:
            async with async_session() as session:
                result = await session.execute(select(UserPayed))
                subscriptions = result.scalars().all()
                
                synced_count = 0
                for sub in subscriptions:
                    sub_data = {
                        'user_id': sub.tg_id,
                        'plan_type': 'standard',
                        'start_date': sub.date_start.isoformat() if sub.date_start else None,
                        'end_date': sub.date_exp.isoformat() if sub.date_exp else None,
                        'is_active': True,
                        'created_at': sub.date_start.isoformat() if sub.date_start else None,
                        'updated_at': datetime.utcnow().isoformat()
                    }
                    
                    if await supabase_client.upsert_subscription(sub_data):
                        synced_count += 1
                
                logger.info(f"[OK] Synced {synced_count} subscriptions to Supabase")
                return synced_count
                
        except Exception as e:
            logger.error(f"[ERROR] Failed to sync subscriptions: {e}")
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
                    logger.warning(f"[WARNING] User {tg_id} not found in SQLite")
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
                    logger.info(f"[OK] User {tg_id} synced to Supabase")
                
                return success
                
        except Exception as e:
            logger.error(f"[ERROR] Failed to sync user {tg_id}: {e}")
            return False


# Singleton instance
supabase_sync = SupabaseSync()
