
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
from app import keyboards as kb
import json
import database.requests as rq

import redis.asyncio as aioredis
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

REDIS_CHANNEL = "discord_invite"
REDIS_URL = "redis://localhost:6379"  # legacy; replaced by shared client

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
        # Перевірка кожну хвилину для швидкої реакції
        self.scheduler.add_job(
            self.check_expired_users,
            trigger=CronTrigger(minute="*"),
            id='check_expired_users',
            replace_existing=True
        )
        
        # Повна перевірка раз на 24 години (о 03:00 ночі)
        self.scheduler.add_job(
            self.full_subscription_check,
            trigger=CronTrigger(hour=3, minute=0),
            id='full_subscription_check_24h',
            replace_existing=True
        )
        
        self.scheduler.start()
        try:
            # Use shared Redis client with fakeredis fallback
            from app.redis_client import create_redis_client
            self.redis_client = await create_redis_client()
        except Exception as e:
            logger.warning(f"Redis unavailable, using in-memory fallback: {e}")
            self.redis_client = None
        logger.info("✅ Планувальник Kick from Chat запущено")
        
        # Запускаємо повну перевірку одразу при старті
        logger.info("🔍 Запуск початкової перевірки підписок...")
        await self.full_subscription_check()

    async def full_subscription_check(self):
        """Повна перевірка всіх підписок та кік з Telegram + Discord"""
        logger.info("="*50)
        logger.info("🔍 [24H CHECK] Початок повної перевірки підписок...")
        logger.info("="*50)
        
        kicked_count = 0
        error_count = 0
        
        try:
            # Отримуємо всіх користувачів з простроченою підпискою
            list_id = await rq.get_id_run_out()
            logger.info(f"📋 Знайдено {len(list_id)} користувачів з простроченою підпискою")
            
            for user_id in list_id:
                try:
                    # Перевіряємо чи не адмін
                    try:
                        member = await self.bot.get_chat_member(self.group_id, user_id)
                        if member.status in ("administrator", "creator"):
                            logger.info(f"⏭️ Пропуск: {user_id} є адміністратором")
                            continue
                    except Exception as e:
                        logger.warning(f"⚠️ Не вдалося перевірити {user_id}: {e}")
                    
                    # Кік з Telegram групи
                    try:
                        await self.bot.ban_chat_member(chat_id=self.group_id, user_id=user_id)
                        await self.bot.unban_chat_member(chat_id=self.group_id, user_id=user_id)
                        logger.info(f"✅ Кік з Telegram: {user_id}")
                        kicked_count += 1
                    except Exception as e:
                        logger.error(f"❌ Помилка кіку з Telegram {user_id}: {e}")
                        error_count += 1
                        continue
                    
                    # Кік з Discord через Redis
                    await self.send_discord_kick(user_id)
                    
                    # Видаляємо з бази даних
                    await rq.delete_user_by_id(user_id)
                    
                    # Сповіщаємо користувача
                    try:
                        text = "⚠️ Увага! Термін дії вашої підписки закінчився.\n\n💳 Для продовження натисніть /payment"
                        await self.bot.send_message(chat_id=int(user_id), text=text, reply_markup=kb.keyboard_main)
                    except Exception:
                        pass  # Користувач міг заблокувати бота
                    
                    # Сповіщаємо адмінів
                    try:
                        data = await rq.get_email_name_to_id(user_id)
                        chat = await self.bot.get_chat(user_id)
                        uname = f"@{chat.username}" if getattr(chat, "username", None) else "—"
                        full_name = getattr(chat, "full_name", None) or data[0]
                        
                        text1 = (
                            f"👋 Закінчився термін підписки:\n"
                            f"👤 {full_name} ({uname})\n"
                            f"🆔 ID: {user_id}\n"
                            f"📧 Email: {data[1]}\n"
                        )
                        await send_admin_receiver(text1, self.bot, self.admin_receiver)
                    except Exception as e:
                        logger.warning(f"Не вдалося надіслати сповіщення адміну: {e}")
                        
                except Exception as e:
                    logger.error(f"❌ Помилка обробки {user_id}: {e}")
                    error_count += 1
                    
        except Exception as e:
            logger.error(f"❌ Помилка повної перевірки: {e}")
        
        logger.info("="*50)
        logger.info(f"✅ [24H CHECK] Перевірка завершена:")
        logger.info(f"   - Кікнуто: {kicked_count}")
        logger.info(f"   - Помилок: {error_count}")
        logger.info("="*50)

    async def check_expired_users(self):
        try:
            list_id = await rq.get_id_run_out()
            print(list_id)
            logger.info(f"[TARGET] delete ids from db and groups: {list_id}")
            for user_id in list_id:
                # Skip if user is admin or chat invalid
                try:
                    member = await self.bot.get_chat_member(self.group_id, user_id)
                    if member.status in ("administrator", "creator"):
                        logger.info(f"⏭️ Skip kick: {user_id} is admin/creator")
                        continue
                except Exception as e:
                    logger.warning(f"[WARNING] Cannot fetch chat member {user_id}: {e}. Skipping.")
                    continue

                # Attempt ban/unban with error handling
                try:
                    await self.bot.ban_chat_member(chat_id=self.group_id, user_id=user_id)
                    await self.bot.unban_chat_member(chat_id=self.group_id, user_id=user_id)
                except Exception as e:
                    logger.error(f"[ERROR] Kick failed for {user_id}: {e}")
                    # Continue to next user without stopping scheduler
                    continue
                await self.send_discord_kick(user_id)
                await rq.delete_user_by_id(user_id)
                logger.info(f"user_if = {user_id} kick from group")
                text = "[SCHEDULE] Увага, термін дії вашої підписки закінчився."
                await self.bot.send_message(chat_id=int(user_id), text=text, reply_markup=kb.keyboard_main)
            ####send admin
                text1 = "👋 Закінчився термін тарифу. [TARGET] Kick з групи:\n"
                data = await rq.get_email_name_to_id(user_id)
                # Отримуємо username користувача для зручного контакту
                try:
                    chat = await self.bot.get_chat(user_id)
                    uname = f"@{chat.username}" if getattr(chat, "username", None) else "—"
                    full_name = getattr(chat, "full_name", None) or data[0]
                except Exception:
                    uname = "—"
                    full_name = data[0]
                text1 += (
                    f"[USER] {full_name} ({uname})\n"
                    f"🆔 ID: {user_id}\n"
                    f"📧 Email: {data[1]}\n"
                )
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
            if self.redis_client:
                await self.redis_client.publish(REDIS_CHANNEL, json.dumps(message))
            else:
                logger.warning("Redis client not available; cannot publish Discord kick message")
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
        try:
            count = 0
            user_ids = await rq.get_users_ids_notification()
            if len(user_ids)>0:
                count = len(user_ids)
                for id in user_ids:
                    rez = await rq.get_set_id_notification(id)
                    if rez:
                        time_left = rez[1] - rez[0]
                        days_left = time_left.days
                        hours_left = time_left.seconds // 3600
                        
                        # [WARNING] ВАЖЛИВО: Якщо підписка вже закінчилась (дні < 0), не відправляємо сповіщення
                        # Планувальник UserExpirationScheduler сам видалить користувача
                        if days_left < 0:
                            logger.info(f"⏭️ Пропускаємо сповіщення для {id} - підписка вже закінчилась ({days_left}д)")
                            continue
                        
                        text = (
                            "[WARNING] <b>Термін підписки закінчується!</b>\n\n"
                            f"⏰ <b>Закінчується:</b> {rez[1].strftime('%d.%m.%Y о %H:%M')}\n"
                            f"[SCHEDULE] <b>Залишилось:</b> {days_left}д {hours_left}г\n\n"
                            "━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                            "[INFO] Щоб залишитись у спільноті:\n"
                            "1️⃣ Перейдіть в меню → <b>⭐ Особистий кабінет</b>\n"
                            "2️⃣ Оберіть тарифний план\n"
                            "3️⃣ Оплатіть підписку\n\n"
                            "Не втрачайте доступ до ексклюзивного контенту! [START]"
                        )
                        
                        await self.bot.send_message(chat_id=id, text=text, parse_mode="HTML", reply_markup=kb.keyboard_main)
                        print(f"days left = {days_left}")
                        if days_left<1.5:
                            # Надсилаємо адмінам сповіщення з усіма даними для зв'язку
                            text1 = "👋 Залишилось менше дня до завершення підписки:\n"
                            data = await rq.get_email_name_to_id(id)
                            try:
                                chat = await self.bot.get_chat(id)
                                uname = f"@{chat.username}" if getattr(chat, "username", None) else "—"
                                full_name = getattr(chat, "full_name", None) or data[0]
                            except Exception:
                                uname = "—"
                                full_name = data[0]
                            text1 += (
                                f"[USER] {full_name} ({uname})\n"
                                f"🆔 ID: {id}\n"
                                f"📧 Email: {data[1]}\n"
                            )
                            print(data)
                            await send_admin_receiver(text1, self.bot, self.admin_receiver)
        except Exception as e:
            logger.error(f" check_notification_users - {e}")
        logger.info(f"Notification done, count = {count}")
    

async def send_admin_receiver(text1:str, bot, ids):
    try:
        for id_x in ids:
            await bot.send_message(chat_id=int(id_x), text=text1)
    except Exception as e:
        logger.error(f"send_admin_receiver - {e}")


