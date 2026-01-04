import os
from dotenv import load_dotenv
load_dotenv()
from app.redis_client import create_redis_client
from datetime import datetime, timedelta
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
import asyncio
import json
from app.util import read_json_payment, load_settings
import database.requests as rq
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379")
REDIS_PAYMENT_CHANNEL = "payment_notifications"
REDIS_URL_DISCORD = "redis_url_discord"
REDIS_INVITE_DISCORD = "discord_invite"


settings = load_settings()
#GROUP_IDS = [-4865993157]
GROUP_IDS = settings["group_id"]# [-1003152454452]

info_payment = read_json_payment()

def get_days(price: float) -> int:
    for x in info_payment:
        if abs(x["cost"]-price)<2.5:
            return x["days"]

class PaymentListener:
    def __init__(self, bot):
        self.bot = bot
        self.redis_client = None
        self.pubsub = None
        self.listener_task = None
    
    async def resend_missing_invites(self):
        """Перевіряє та надсилає Discord інвайти користувачам, які їх не отримали"""
        try:
            # Отримуємо користувачів, які оплатили але не мають Discord посилання
            users = await rq.get_users_without_discord()
            if not users:
                logger.info("[OK] Всі користувачі мають Discord посилання")
                return
                
            logger.info(f"🔍 Знайдено {len(users)} користувачів без Discord посилання")
            
            for user in users:
                tg_id = user.get('tg_id')
                days = user.get('day_plan')
                
                if tg_id and days:
                    logger.info(f"[SYNC] Створюю новий Discord інвайт для користувача {tg_id}")
                    await self.create_invite_discord(tg_id, days)
                    
            logger.info("[OK] Завершено перевірку та відправку відсутніх Discord інвайтів")
        except Exception as e:
            logger.error(f"[ERROR] Помилка при перевірці відсутніх Discord інвайтів: {e}", exc_info=True)

    async def start(self):
        self.redis_client = await create_redis_client()
        # pubsub() exists on both redis.asyncio.Redis and fakeredis.FakeRedis
        self.pubsub = self.redis_client.pubsub()
        await self.pubsub.subscribe(
            REDIS_PAYMENT_CHANNEL,
            REDIS_URL_DISCORD,
        )
        
        # Запускаем задачу прослушивания
        self.listener_task = asyncio.create_task(self._listen())
        print(f"Payment listener started on channel: {REDIS_PAYMENT_CHANNEL}")
        
        # Перевіряємо користувачів без Discord посилань
        await self.resend_missing_invites()
    
    async def stop(self):
        if self.listener_task:
            self.listener_task.cancel()
        if self.pubsub:
            await self.pubsub.unsubscribe(REDIS_PAYMENT_CHANNEL)
            await self.pubsub.close()
        if self.redis_client:
            await self.redis_client.close()
    
    async def _listen(self):
        try:
            async for message in self.pubsub.listen():
                if message["type"] == "message":
                    channel = message["channel"]
                    if channel== REDIS_PAYMENT_CHANNEL:
                        await self._process_message(message["data"])
                    elif channel == REDIS_URL_DISCORD:
                        await self._process_message_url_discord(message["data"])

        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"Error in payment listener: {e}")
    
    async def _process_message(self, data: str):
        try:
            notification = json.loads(data)
            tg_id = notification.get("tg_id")
            status = notification.get("status")
            amount = notification.get("amount")
            days = get_days(amount)
            logging.info(f" redis listener-server recive: {notification}")
            if status == "completed":
                await self.create_invite_discord(tg_id, days)
                invate_link = await self.addgroup(tg_id, days)
                add_pay = await rq.add_userpayes(tg_id=tg_id,
                                        price_plan=amount,
                                        day_plan=days,
                                        tg_link=invate_link,
                                        disc_link=""
                                        )
                if add_pay:
                    await self.bot.send_message(tg_id,  "[OK] Оплата успішно проведена!\n")
                    # Онбординг після успішної оплати (Блок 9)
                    from app.yamato_funnel import send_onboarding
                    notion_url = "https://notion.so/yamato-start"  # Замінити на реальний лінк
                    await send_onboarding(self.bot, tg_id, notion_url)
                else:
                    await self.bot.send_message(tg_id, "звяжіться з менеджером, проблеми з базою.")
            elif status == "failed":
                text = (
                    "[ERROR] Оплата не прошла\n"
                    )
                logger.info(f"from webhook_payment, {text}")
            elif status == "none":
                await self.bot.send_message(tg_id,  " [ERROR] Оплата не проведена, або мережа перегружена\n")
                logger.info(f" dont found pay: {tg_id}")
        except Exception as e:
            logging.error(f"_process_payment_message - {e}")

    async def _process_message_url_discord(self, data: str):
        try:
            notification = json.loads(data)
            tg_id = notification.get("tg_id")
            url = notification.get("invite_url")
            logger.info(f"📥 Отримано Discord invite для tg_id={tg_id}:")
            logger.info(f"   URL: {url}")
            
            # Зберігаємо в базу
            saved = await rq.set_invite_discord(
                    tg_id = tg_id,
                    disd_url = url
                    )
            logger.info(f"💾 Збережено в базу: {'[OK]' if saved else '[ERROR]'}")
            
            # Відправляємо гарно оформлене повідомлення з Discord invite
            try:
                await self.bot.send_message(
                    tg_id,
                    f"🎮 <b>Discord запрошення</b>\n\n"
                    f"🔗 Ваше особисте запрошення до Discord:\n"
                    f"{url}\n\n"
                    f"[WARNING] <b>Увага!</b> Це посилання одноразове і дійсне протягом терміну підписки.",
                    parse_mode="HTML"
                )
                logger.info(f"[OK] Discord invite надіслано користувачу {tg_id}")
            except Exception as e:
                error_msg = str(e)
                if "Forbidden: bot was blocked by the user" in error_msg:
                    logger.warning(f"[WARNING] Користувач {tg_id} заблокував бота - Discord invite створено, але не доставлено")
                elif "Bad Request: chat not found" in error_msg:
                    logger.warning(f"[WARNING] Чат з користувачем {tg_id} не знайдено - Discord invite створено, але не доставлено")
                else:
                    logger.error(f"[ERROR] Помилка відправки Discord invite користувачу {tg_id}: {e}")
            
            logging.info(f"[OK] Процес створення Discord invite завершено для {tg_id}")
        except Exception as e:
            logger.error(f"_process_message_url_discord - {e}")

    async def create_invite_discord(self, tg_id:int, days:int):
        try:
            message = {
                "tg_id": tg_id,
                "max_age": days*3600,
                "command": "new"  
            }
            
            logger.info(f"📤 Відправляємо запит на створення Discord invite для tg_id={tg_id}, days={days}")
            logger.info(f"   Канал Redis: {REDIS_INVITE_DISCORD}")
            logger.info(f"   Повідомлення: {json.dumps(message, indent=2)}")
            
            # Перевіряємо з'єднання з Redis
            try:
                await self.redis_client.ping()
                logger.info("   Redis з'єднання активне (ping successful)")
            except Exception as e:
                logger.error(f"   [WARNING] Проблема з Redis з'єднанням: {e}")
            
            # Відправляємо повідомлення
            result = await self.redis_client.publish(REDIS_INVITE_DISCORD, json.dumps(message))
            logger.info(f"[OK] Запит на Discord invite відправлено в Redis (receivers: {result})")
        except Exception as e:
            logger.error(f"[ERROR] Помилка create_invite_discord: {e}", exc_info=True)


    async def addgroup(self, tg_id:int, days:int):
        expiration = datetime.now() + timedelta(days=days)
        try:
            group_id = GROUP_IDS[0]
            thread_id = settings.get("group_threads", {}).get("main")  # ID топіку/гілки
            
            # Створюємо ОДНОРАЗОВИЙ invite link
            try:
                invite_link_obj = await self.bot.create_chat_invite_link(
                    chat_id=group_id,
                    name=f"Access for user {tg_id}",
                    expire_date=expiration,
                    member_limit=1  # ОДНОРАЗОВЕ посилання
                )
                invite_link = invite_link_obj.invite_link
                logger.info(f"[OK] Одноразовий інвайт створено для {tg_id}: {invite_link}")
                
                await self.bot.send_message(
                    tg_id,
                    f"� <b>Telegram група</b>\n\n"
                    f"�🔗 Ваше запрошення до групи:\n{invite_link}\n\n"
                    f"[WARNING] Це посилання одноразове.",
                    parse_mode="HTML"
                )
                
                # Якщо є thread_id, додатково надсилаємо інструкцію
                if thread_id:
                    await self.bot.send_message(
                        tg_id,
                        f"📌 Після приєднання перейдіть в гілку (topic) з ID: {thread_id}"
                    )
                
                return invite_link
            except Exception as e:
                logger.error(f"[ERROR] Помилка створення invite link: {e}")
                logger.error(f"Переконайтесь, що бот є адміністратором групи {group_id}")
                return None
        except Exception as e:
            logger.error(f"problem messga = {e}")
            return None

    

