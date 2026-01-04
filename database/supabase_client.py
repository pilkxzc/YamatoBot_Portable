"""
🔗 SUPABASE CLIENT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Клієнт для роботи з Supabase
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

from supabase import create_client, Client
from supabase_config import SUPABASE_URL, SUPABASE_KEY
import logging
from typing import Optional, Dict, Any, List
import asyncio
from datetime import datetime

logger = logging.getLogger(__name__)


class SupabaseClient:
    """Клієнт для роботи з Supabase"""
    
    _instance: Optional['SupabaseClient'] = None
    _client: Optional[Client] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._client is None:
            self._initialize_client()
    
    def _initialize_client(self):
        """Ініціалізація Supabase клієнта"""
        try:
            self._client = create_client(SUPABASE_URL, SUPABASE_KEY)
            logger.info("[OK] Supabase client initialized")
        except Exception as e:
            logger.error(f"[ERROR] Failed to initialize Supabase client: {e}")
            logger.warning("[WARNING] Bot will continue without Supabase sync")
            self._client = None  # Don't raise, just set to None
    
    @property
    def client(self) -> Client:
        """Отримати Supabase клієнта"""
        if self._client is None:
            self._initialize_client()
        return self._client
    
    def is_available(self) -> bool:
        """Перевірити чи доступний Supabase"""
        return self._client is not None
    
    # ═══════════════════════════════════════════════════════════
    # [USER] USER OPERATIONS
    # ═══════════════════════════════════════════════════════════
    
    async def upsert_user(self, user_data: Dict[str, Any]) -> bool:
        """Додати або оновити користувача"""
        if not self.is_available():
            logger.debug("[SKIP] Supabase unavailable, skipping user upsert")
            return False
        try:
            result = await asyncio.to_thread(
                self.client.table('users').upsert(user_data, on_conflict='tg_id').execute
            )
            logger.info(f"[OK] User {user_data.get('tg_id')} synced to Supabase")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Failed to upsert user: {e}")
            return False
    
    async def get_user(self, tg_id: int) -> Optional[Dict[str, Any]]:
        """Отримати користувача за Telegram ID"""
        if not self.is_available():
            return None
        try:
            result = await asyncio.to_thread(
                lambda: self.client.table('users').select('*').eq('tg_id', tg_id).execute()
            )
            if result.data:
                return result.data[0]
            return None
        except Exception as e:
            logger.error(f"[ERROR] Failed to get user {tg_id}: {e}")
            return None
    
    async def get_all_users(self) -> List[Dict[str, Any]]:
        """Отримати всіх користувачів"""
        if not self.is_available():
            return []
        try:
            result = await asyncio.to_thread(
                lambda: self.client.table('users').select('*').execute()
            )
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"[ERROR] Failed to get all users: {e}")
            return []
    
    # ═══════════════════════════════════════════════════════════
    # [PAYMENT] SUBSCRIPTION OPERATIONS
    # ═══════════════════════════════════════════════════════════
    
    async def upsert_subscription(self, subscription_data: Dict[str, Any]) -> bool:
        """Додати або оновити підписку"""
        if not self.is_available():
            return False
        try:
            # Якщо є id - оновлюємо, інакше створюємо
            result = await asyncio.to_thread(
                self.client.table('subscriptions').upsert(subscription_data).execute
            )
            logger.info(f"[OK] Subscription for user {subscription_data.get('user_id')} synced")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Failed to upsert subscription: {e}")
            return False
    
    async def get_user_subscription(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Отримати підписку користувача"""
        if not self.is_available():
            return None
        try:
            result = await asyncio.to_thread(
                lambda: self.client.table('subscriptions')
                .select('*')
                .eq('user_id', user_id)
                .order('created_at', desc=True)
                .limit(1)
                .execute()
            )
            if result.data:
                return result.data[0]
            return None
        except Exception as e:
            logger.error(f"[ERROR] Failed to get subscription for user {user_id}: {e}")
            return None
    
    # ═══════════════════════════════════════════════════════════
    # [ORDER] USER ORDER OPERATIONS
    # ═══════════════════════════════════════════════════════════
    
    async def upsert_order(self, order_data: Dict[str, Any]) -> bool:
        """Додати або оновити замовлення користувача"""
        if not self.is_available():
            return False
        try:
            result = await asyncio.to_thread(
                self.client.table('user_orders').upsert(order_data, on_conflict='tg_id').execute
            )
            logger.info(f"[OK] Order for user {order_data.get('tg_id')} synced")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Failed to upsert order: {e}")
            return False
    
    async def get_user_order(self, tg_id: int) -> Optional[Dict[str, Any]]:
        """Отримати замовлення користувача"""
        if not self.is_available():
            return None
        try:
            result = await asyncio.to_thread(
                lambda: self.client.table('user_orders')
                .select('*')
                .eq('tg_id', tg_id)
                .limit(1)
                .execute()
            )
            if result.data:
                return result.data[0]
            return None
        except Exception as e:
            logger.error(f"[ERROR] Failed to get order for user {tg_id}: {e}")
            return None
    
    # ═══════════════════════════════════════════════════════════
    # [SYNC] FUNNEL OPERATIONS
    # ═══════════════════════════════════════════════════════════
    
    async def save_funnel_progress(self, tg_id: int, stage: str, data: Dict[str, Any]) -> bool:
        """Зберегти прогрес воронки"""
        if not self.is_available():
            return False
        try:
            funnel_data = {
                'tg_id': tg_id,
                'stage': stage,
                'data': data,
                'updated_at': datetime.utcnow().isoformat()
            }
            result = await asyncio.to_thread(
                self.client.table('funnel_progress').upsert(funnel_data, on_conflict='tg_id').execute
            )
            logger.debug(f"[OK] Funnel progress saved for {tg_id}")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Failed to save funnel progress: {e}")
            return False
    
    # ═══════════════════════════════════════════════════════════
    # [INFLUENCER] INFLUENCER OPERATIONS
    # ═══════════════════════════════════════════════════════════
    
    async def upsert_influencer(self, influencer_data: Dict[str, Any]) -> bool:
        """Додати або оновити інфлюенсера"""
        if not self.is_available():
            return False
        try:
            result = await asyncio.to_thread(
                self.client.table('influencers').upsert(influencer_data, on_conflict='tg_id').execute
            )
            logger.debug(f"[OK] Influencer {influencer_data.get('tg_id')} synced")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Failed to upsert influencer: {e}")
            return False
    
    async def upsert_influencer_id(self, influencer_id_data: Dict[str, Any]) -> bool:
        """Додати або оновити зв'язок користувача з промокодом"""
        if not self.is_available():
            return False
        try:
            result = await asyncio.to_thread(
                self.client.table('influencer_ids').upsert(influencer_id_data, on_conflict='tg_id').execute
            )
            logger.debug(f"[OK] Influencer ID {influencer_id_data.get('tg_id')} synced")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Failed to upsert influencer ID: {e}")
            return False
    
    async def load_funnel_progress(self, tg_id: int) -> Optional[Dict[str, Any]]:
        """Завантажити прогрес воронки"""
        if not self.is_available():
            return None
        try:
            result = await asyncio.to_thread(
                lambda: self.client.table('funnel_progress')
                .select('*')
                .eq('tg_id', tg_id)
                .execute()
            )
            if result.data:
                return result.data[0].get('data')
            return None
        except Exception as e:
            logger.error(f"[ERROR] Failed to load funnel progress: {e}")
            return None
    
    # ═══════════════════════════════════════════════════════════
    # [MONEY] PAYMENT OPERATIONS
    # ═══════════════════════════════════════════════════════════
    
    async def save_payment(self, payment_data: Dict[str, Any]) -> bool:
        """Зберегти платіж"""
        if not self.is_available():
            return False
        try:
            result = await asyncio.to_thread(
                self.client.table('payments').insert(payment_data).execute
            )
            logger.info(f"[OK] Payment saved: {payment_data.get('transaction_id')}")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Failed to save payment: {e}")
            return False
    
    async def get_user_payments(self, user_id: int) -> List[Dict[str, Any]]:
        """Отримати всі платежі користувача"""
        if not self.is_available():
            return []
        try:
            result = await asyncio.to_thread(
                lambda: self.client.table('payments')
                .select('*')
                .eq('user_id', user_id)
                .order('created_at', desc=True)
                .execute()
            )
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"[ERROR] Failed to get payments for user {user_id}: {e}")
            return []
    
    # ═══════════════════════════════════════════════════════════
    # 🔧 UTILITY OPERATIONS
    # ═══════════════════════════════════════════════════════════
    
    async def health_check(self) -> bool:
        """Перевірка підключення до Supabase"""
        if not self.is_available():
            logger.debug("[SKIP] Supabase unavailable")
            return False
        try:
            result = await asyncio.to_thread(
                lambda: self.client.table('users').select('count').limit(1).execute()
            )
            logger.info("[OK] Supabase health check: OK")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Supabase health check failed: {e}")
            return False


# Singleton instance
supabase_client = SupabaseClient()
