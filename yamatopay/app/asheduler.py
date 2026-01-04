
import asyncio
import logging
from datetime import datetime
from typing import Optional

import redis.asyncio as redis
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import ChatMemberUpdated
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import json
import database.requests as rq

import redis.asyncio as aioredis
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

REDIS_CHANNEL = "discord_invite"
REDIS_URL = "redis://localhost:6379"

def read_json_file(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            data = json.load(file)
        return data
    except FileNotFoundError:
        print(f"Файл по пути {file_path} не найден.")
    except json.JSONDecodeError:
        print(f"Ошибка при разборе JSON в файле {file_path}.")
    except Exception as e:
        print(f"Произошла непредвиденная ошибка: {e}")


class UserExpirationScheduler:
    def __init__(self, bot: Bot):
        self.bot = bot
        self.scheduler = AsyncIOScheduler()
        self.param = read_json_file("settings.json")
        self.group_id = self.param["group_id"][0]
        self.admin_id = self.param["admin_id"][0]
        self.admin_receiver = self.param["admin_receiver"]
        self.redis_client = None
        
    async def start(self):
        self.scheduler.add_job(
            self.check_expired_users,
            trigger=CronTrigger(minute="*"),
            id='check_expired_users',
            replace_existing=True
        )
        self.scheduler.start()
        self.redis_client = await redis.from_url(REDIS_URL, decode_responses=True)
        logger.info("Планировщик Kick from Chat запущен")

    async def check_expired_users(self):
        try:
            list_id = await rq.get_id_run_out()
            print(list_id)
            logger.info(f"[TARGET] delete ids from db and groups: {list_id}")
            for user_id in list_id:
                await self.bot.ban_chat_member(
                        chat_id = self.group_id,
                        user_id = user_id
                        )
                await self.bot.unban_chat_member(
                        chat_id = self.group_id,
                        user_id = user_id
                        )
                await self.send_discord_kick(user_id)
                await rq.delete_user_by_id(user_id)
                logger.info(f"user_if = {user_id} kick from group")
                text = "[SCHEDULE] Увага, термін дії вашої підписки закінчився."
                await self.bot.send_message(chat_id=int(user_id), text=text)
            ####send admin
                text1 = "👋 зікінчився термін тарифу. [TARGET] kick:\n"
                data = await rq.get_email_name_to_id(user_id)
                text1 += f"[USER]   {data[0]} \t:\t{data[1]}\n"
                await send_admin_receiver(text1, self.bot, self.admin_receiver)

        except Exception as e:
            logger.error(f" check_expired_users - {e}")
        logger.info("Проверка завершена ")

    async def stop(self):
        if self.redis_client:
            await self.redis_client.close()

    async def send_discord_kick(self, tg_id:int):
        try:
            message = {
                "command": "delete",
                "tg_id":  tg_id
            } 
            await self.redis_client.publish(REDIS_CHANNEL, json.dumps(message))
        except Exception as e:
            logger.error(f"send_discord_kick - {e}")


class UserNotification:
    def __init__(self, bot: Bot):
        self.bot = bot
        self.scheduler = AsyncIOScheduler()
        self.param = read_json_file("settings.json")
        self.group_id = self.param["group_id"][0]
        self.admin_id = self.param["admin_id"][0]
        self.admin_receiver = self.param["admin_receiver"]

    async def start(self):
        self.scheduler.add_job(
            self.check_notification_users,
            trigger=CronTrigger(minute="*"),
            id='check_notification_users',
            replace_existing=True
        )
        self.scheduler.start()
        logger.info("Планировщик Notifications запущен")

    async def check_notification_users(self):
        """
        Перевірка користувачів для надсилання нотифікацій
        Надсилає ТІЛЬКИ ОДИН РАЗ повідомлення про закінчення підписки
        """
        try:
            count = 0
            user_ids = await rq.get_users_ids_notification()
            
            if len(user_ids) > 0:
                count = len(user_ids)
                for id in user_ids:
                    rez = await rq.get_set_id_notification(id)
                    if rez:
                        now = rez[0]  # datetime.now()
                        expires = rez[1]  # date_exp
                        time_left = expires - now
                        days_left = time_left.days
                        hours_left = time_left.seconds // 3600
                        
                        # [WARNING] ВАЖЛИВО: Пропускаємо якщо підписка вже закінчилась
                        if days_left < 0:
                            logger.warning(f"[ERROR] Skipping user {id} - subscription already expired ({days_left} days)")
                            continue
                        
                        # Форматуємо дату вручну (без strftime для уникнення помилок кодування)
                        date_str = f"{expires.day:02d}.{expires.month:02d}.{expires.year} {expires.hour:02d}:{expires.minute:02d}"
                        
                        text = (
                            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                            "[WARNING] **ПІДПИСКА ЗАКІНЧУЄТЬСЯ**\n"
                            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                            "👋 Увага! Термін вашої підписки майже закінчився.\n\n"
                        )
                        
                        if days_left == 0:
                            text += f"⏰ **Закінчується СЬОГОДНІ о {expires.hour:02d}:{expires.minute:02d}**\n"
                            text += f"[SCHEDULE] **Залишилось:** {hours_left} годин\n\n"
                        else:
                            text += f"⏰ **Закінчується:** {date_str}\n"
                            text += f"[SCHEDULE] **Залишилось:** {days_left} днів {hours_left} годин\n\n"
                        
                        text += (
                            "[INFO] **Щоб продовжити доступ:**\n"
                            "   • Натисніть '[PAYMENT] Оплата'\n"
                            "   • Оберіть тариф\n"
                            "   • Оплатіть зручним способом\n\n"
                            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
                        )
                        
                        await self.bot.send_message(chat_id=id, text=text, parse_mode="Markdown")
                        logger.info(f"[OK] Notification sent to user {id}: {days_left} days left")
                        
                        # Відправляємо адміну якщо менше 1.5 днів
                        if days_left < 1.5:
                            text1 = "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                            text1 += "[WARNING] **ПІДПИСКА ЗАКІНЧУЄТЬСЯ**\n"
                            text1 += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                            text1 += f"👋 Залишилось менше {days_left} дня\n\n"
                            data = await rq.get_email_name_to_id(id)
                            text1 += f"[USER] **Користувач:** {data[0]}\n"
                            text1 += f"📧 **Email:** {data[1]}\n"
                            text1 += f"🆔 **ID:** {id}\n"
                            await send_admin_receiver(text1, self.bot, self.admin_receiver)
                            
        except Exception as e:
            logger.error(f"check_notification_users - {e}", exc_info=True)
        
        logger.info(f"[OK] Notification check done, processed = {count} users")
    

async def send_admin_receiver(text1:str, bot, ids):
    try:
        for id_x in ids:
            await bot.send_message(chat_id=int(id_x), text=text1)
    except Exception as e:
        logger.error(f"send_admin_receiver - {e}")


