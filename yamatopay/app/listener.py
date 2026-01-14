"""
💰 Payment Listener
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Слухач повідомлень про оплату через Redis
Обробка платежів та створення запрошень
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import redis.asyncio as redis  # kept for type hints; actual client may be fakeredis
from datetime import datetime, timedelta
import logging
import asyncio
import json
from app.util import read_json_payment, load_settings
from app.redis_client import create_redis_client
import database.requests as rq

# ════════════════════════════════════════════════════════════════
# 🔧 CONFIGURATION
# ════════════════════════════════════════════════════════════════

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

REDIS_PAYMENT_CHANNEL = "payment_notifications"
REDIS_URL_DISCORD = "redis_url_discord"
REDIS_INVITE_DISCORD = "discord_invite"

settings = load_settings()
GROUP_IDS = settings["group_id"]
info_payment = read_json_payment()

# ════════════════════════════════════════════════════════════════
# 🛠️ HELPER FUNCTIONS
# ════════════════════════════════════════════════════════════════

def get_days(price: float) -> int:
    """
    🔍 Визначити кількість днів за ціною тарифу
    
    Args:
        price: Ціна тарифу
    
    Returns:
        Кількість днів підписки
    """
    for x in info_payment:
        if abs(x["cost"] - price) < 2.5:
            return x["days"]

# ════════════════════════════════════════════════════════════════
# 💰 PAYMENT LISTENER CLASS
# ════════════════════════════════════════════════════════════════

class PaymentListener:
    """
    🎧 Клас для прослуховування повідомлень про оплату
    
    Отримує повідомлення через Redis та обробляє:
    - ✅ Успішні платежі
    - ❌ Невдалі платежі  
    - 🔗 Створення запрошень в Discord/Telegram
    """
    
    def __init__(self, bot):
        self.bot = bot
        self.redis_client = None
        self.pubsub = None
        self.listener_task = None
    
    async def start(self):
        """🚀 Запустити слухач"""
        logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        logger.info("🎧 Starting Payment Listener...")
        # Use shared create_redis_client which falls back to fakeredis when Redis is unavailable
        self.redis_client = await create_redis_client()
        self.pubsub = self.redis_client.pubsub()
        await self.pubsub.subscribe(
            REDIS_PAYMENT_CHANNEL, 
            REDIS_URL_DISCORD
        )
        
        # Запускаємо задачу прослуховування
        self.listener_task = asyncio.create_task(self._listen())
        
        logger.info(f"✅ Subscribed to channels:")
        logger.info(f"   📢 {REDIS_PAYMENT_CHANNEL}")
        logger.info(f"   📢 {REDIS_URL_DISCORD}")
        logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    async def stop(self):
        """🛑 Зупинити слухач"""
        logger.info("🛑 Stopping Payment Listener...")
        
        if self.listener_task:
            self.listener_task.cancel()
        if self.pubsub:
            await self.pubsub.unsubscribe(REDIS_PAYMENT_CHANNEL)
            await self.pubsub.close()
        if self.redis_client:
            await self.redis_client.close()
            
        logger.info("✅ Payment Listener stopped")
    
    async def _listen(self):
        """🎧 Основний цикл прослуховування"""
        try:
            logger.info("👂 Listening for payment notifications...")
            
            async for message in self.pubsub.listen():
                if message["type"] == "message":
                    channel = message.get("channel")
                    data = message.get("data")

                    # Normalize channel/data to str for both redis and fakeredis
                    if isinstance(channel, bytes):
                        channel = channel.decode()
                    if isinstance(data, bytes):
                        data = data.decode()
                    
                    if channel == REDIS_PAYMENT_CHANNEL:
                        logger.info(f"💰 Payment notification received")
                        await self._process_message(data)
                    elif channel == REDIS_URL_DISCORD:
                        logger.info(f"🔗 Discord URL notification received")
                        await self._process_message_url_discord(data)

        except asyncio.CancelledError:
            logger.info("⚠️  Listener task cancelled")
        except Exception as e:
            logger.error(f"❌ Error in payment listener: {e}", exc_info=True)
    
    async def _process_message(self, data: str):
        """
        [💳] Обробити повідомлення про оплату
        
        Args:
            data: JSON з даними про платіж
        """
        try:
            notification = json.loads(data)
            tg_id = notification.get("tg_id")
            status = notification.get("status")
            amount = notification.get("amount")
            days = get_days(amount)
            
            logger.info(f"📈 Payment details:")
            logger.info(f"   👤 User ID: {tg_id}")
            logger.info(f"   💵 Amount: ${amount}")
            logger.info(f"   ⏰ Days: {days}")
            logger.info(f"   ⚡ Status: {status}")
            
            if status == "completed":
                logger.info("✅ Processing successful payment...")
                
                # Створюємо запрошення Discord
                await self.create_invite_discord(tg_id, days)
                
                # Додаємо в Telegram групу
                invite_link = await self.addgroup(tg_id, days)
                
                # Додаємо запис в БД
                add_pay = await rq.add_userpayes(
                    tg_id=tg_id,
                    price_plan=amount,
                    day_plan=days,
                    tg_link=invite_link,
                    disc_link=""
                )
                
                if add_pay:
                    await self.bot.send_message(
                        tg_id,  
                        "✅ Оплата успішно проведена!\n"
                        "🎉 Вітаємо! Доступ активовано."
                    )
                    logger.info(f"✅ Payment processed for user {tg_id}")
                else:
                    await self.bot.send_message(
                        tg_id, 
                        "⚠️ Зв'яжіться з менеджером, проблеми з базою."
                    )
                    logger.error(f"❌ Database error for user {tg_id}")
                    
            elif status == "failed":
                text = "❌ Оплата не пройшла\n"
                logger.warning(f"❌ Payment failed for user {tg_id}")
                await self.bot.send_message(tg_id, text)
                
            elif status == "none":
                await self.bot.send_message(
                    tg_id,  
                    "❌ Оплата не проведена, або мережа перегружена\n"
                    "🔄 Спробуйте пізніше або зв'яжіться з підтримкою"
                )
                logger.warning(f"⚠️  Payment not found for user {tg_id}")
                
        except Exception as e:
            logger.error(f"❌ Error processing payment message: {e}", exc_info=True)

    async def _process_message_url_discord(self, data: str):
        """
        🔗 Обробити Discord URL
        
        Args:
            data: JSON з посиlanням на Discord
        """
        try:
            notification = json.loads(data)
            tg_id = notification.get("tg_id")
            url = notification.get("invite_url")
            
            await rq.set_invite_discord(
                tg_id=tg_id,
                disd_url=url
            )
            
            try:
                await self.bot.send_message(tg_id, f"🔗 Discord запрошення:\n{url}")
                logger.info(f"✅ Discord invite sent to user {tg_id}")
            except Exception as e:
                error_msg = str(e)
                if "Forbidden: bot was blocked by the user" in error_msg:
                    logger.warning(f"⚠️ User {tg_id} blocked the bot - Discord invite created but not delivered")
                elif "Bad Request: chat not found" in error_msg:
                    logger.warning(f"⚠️ Chat with user {tg_id} not found - Discord invite created but not delivered")
                else:
                    logger.error(f"❌ Error sending Discord invite to user {tg_id}: {e}")
            
        except Exception as e:
            logger.error(f"❌ Error processing Discord URL: {e}", exc_info=True)

    async def create_invite_discord(self, tg_id: int, days: int):
        """
        🎮 Створити запрошення в Discord
        
        Args:
            tg_id: Telegram ID користувача
            days: Кількість днів дії запрошення
        """
        try:
            message = {
                "tg_id": tg_id,
                "max_age": days * 3600,
                "command": "new"  
            }

            await self.redis_client.publish(
                REDIS_INVITE_DISCORD, 
                json.dumps(message)
            )
            logger.info(f"📨 Discord invite request sent for user {tg_id}")
            
        except Exception as e:
            logger.error(f"❌ Error creating Discord invite: {e}", exc_info=True)

    async def addgroup(self, tg_id: int, days: int):
        """
        👥 Додати користувача в Telegram групу
        
        Args:
            tg_id: Telegram ID користувача
            days: Кількість днів дії запрошення
            
        Returns:
            Посилання на запрошення або None
        """
        expiration = datetime.now() + timedelta(days=days)
        
        try:
            invite_link = await self.bot.create_chat_invite_link(
                chat_id=GROUP_IDS[0],
                name=f"link for = {tg_id}",
                expire_date=expiration,
                member_limit=0
            )
            
            await self.bot.send_message(
                tg_id, 
                f"🎉 Ваше запрошення в Telegram групу:\n{invite_link.invite_link}"
            )
            
            logger.info(f"✅ Telegram invite created for user {tg_id}")
            return invite_link.invite_link
            
        except Exception as e:
            logger.error(f"❌ Error creating Telegram invite: {e}", exc_info=True)
            return None

    

