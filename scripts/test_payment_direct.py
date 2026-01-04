#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Прямий тест системи платежів через симуляцію оплати
"""

import os
import sys
import asyncio
import json
from datetime import datetime, timedelta
import logging

# Додаємо шляхи для імпорту
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'yamatopay'))

# Імпорт необхідних модулів
from app.redis_client import create_redis_client
import yamatopay.database.requests as pay_rq
from yamatopay.database.models import init_db as pay_init_db

# Налаштування логування
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('test_payment_direct.log', encoding='utf-8')
    ]
)

logger = logging.getLogger(__name__)

async def test_direct_payment():
    """Прямий тест системи платежів через базу даних"""
    try:
        logger.info("=== Початок тесту прямого платежу ===")
        
        # Ініціалізуємо базу даних yamatopay
        await pay_init_db()
        logger.info("[OK] База даних yamatopay ініціалізована")
        
        # Тестові дані
        test_user_id = 12345678  # Тестовий ID користувача
        test_amount = 199.123    # Тестова сума з копійками
        test_code = "123"        # Тестовий код ідентифікації
        
        logger.info(f"🧪 Тест для користувача: {test_user_id}")
        logger.info(f"[MONEY] Тестова сума: {test_amount} USDT")
        logger.info(f"🔢 Тестовий код: {test_code}")
        
        # 1. Перевіряємо чи користувач існує у базі
        logger.info("\n--- Крок 1: Перевірка користувача ---")
        user_exists = await pay_rq.get_user(test_user_id)
        if not user_exists:
            # Створюємо тестового користувача
            logger.info("[USER] Створюємо тестового користувача")
            await pay_rq.set_user(
                tg_id=test_user_id,
                user_name="Test User",
                price_plan=199
            )
            
            # Додаємо email та промо
            await pay_rq.add_mail(test_user_id, "test@example.com")
            await pay_rq.add_promo(test_user_id, "TEST")
            logger.info("[OK] Тестовий користувач створений")
        else:
            logger.info("[OK] Тестовий користувач вже існує")
        
        # 2. Симулюємо отримання платежу
        logger.info("\n--- Крок 2: Симуляція платежу ---")
        
        # Створюємо Redis клієнт
        redis_client = await create_redis_client()
        logger.info("[OK] Redis клієнт створено")
        
        # Створюємо повідомлення про платіж
        payment_message = {
            "user_id": test_user_id,
            "amount": test_amount,
            "code": test_code,
            "timestamp": datetime.now().isoformat(),
            "status": "confirmed"
        }
        
        # Відправляємо повідомлення у Redis канал
        message_json = json.dumps(payment_message)
        result = await redis_client.publish('usdt_payments', message_json)
        
        logger.info(f"📤 Повідомлення відправлено у канал 'usdt_payments'")
        logger.info(f"[STATS] Кількість підписників: {result}")
        logger.info(f"📨 Повідомлення: {message_json}")
        
        # 3. Чекаємо обробку платежу
        logger.info("\n--- Крок 3: Очікування обробки ---")
        await asyncio.sleep(3)  # Чекаємо 3 секунди
        
        # 4. Перевіряємо чи платіж було оброблено
        logger.info("\n--- Крок 4: Перевірка результату ---")
        
        # Перевіряємо статус користувача після платежу
        user_after_payment = await pay_rq.get_user(test_user_id)
        if user_after_payment:
            expiration_time = await pay_rq.user_get_exptime(test_user_id)
            if expiration_time:
                logger.info(f"[OK] Користувач активний до: {expiration_time}")
                time_left = expiration_time - datetime.now()
                logger.info(f"⏰ Залишилось часу: {time_left.days} днів")
            else:
                logger.info("[ERROR] Термін дії підписки не знайдено")
        
        # 5. Перевіряємо логи платежів
        try:
            # Читаємо лог платежів
            if os.path.exists('payment_log.txt'):
                with open('payment_log.txt', 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    recent_logs = lines[-10:]  # Останні 10 рядків
                    logger.info("\n📋 Останні записи в логу платежів:")
                    for line in recent_logs:
                        logger.info(f"   {line.strip()}")
        except Exception as e:
            logger.warning(f"[WARNING] Не вдалося прочитати лог платежів: {e}")
        
        await redis_client.close()
        logger.info("\n=== Тест завершено ===")
        
    except Exception as e:
        logger.error(f"[ERROR] Помилка під час тесту: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_direct_payment())