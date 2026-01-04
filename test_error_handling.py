"""
Тест обробки помилок Telegram
"""

import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def handle_telegram_error(e: Exception, user_id: int, context: str = "") -> None:
    """
    Обробка помилок Telegram API
    Не логує ERROR для звичайних ситуацій (заблокований бот, не запущений)
    """
    error_msg = str(e).lower()
    
    if "chat not found" in error_msg:
        logger.warning(f"⚠️ [{context}] Користувач {user_id} не запустив бота")
    elif "bot was blocked" in error_msg or "blocked by user" in error_msg:
        logger.warning(f"⚠️ [{context}] Користувач {user_id} заблокував бота")
    elif "user is deactivated" in error_msg:
        logger.warning(f"⚠️ [{context}] Акаунт {user_id} деактивований")
    elif "forbidden" in error_msg:
        logger.warning(f"⚠️ [{context}] Немає доступу до {user_id}")
    else:
        logger.error(f"❌ [{context}] Помилка для {user_id}: {e}")


# Тести
print("=" * 60)
print("ТЕСТ ОБРОБКИ ПОМИЛОК TELEGRAM")
print("=" * 60)

# Тест 1: chat not found
try:
    raise Exception("Telegram server says - Bad Request: chat not found")
except Exception as e:
    handle_telegram_error(e, 7113462677, "ОНБОРДИНГ")

# Тест 2: bot blocked
try:
    raise Exception("Forbidden: bot was blocked by the user")
except Exception as e:
    handle_telegram_error(e, 7113462677, "БЛОК 2")

# Тест 3: deactivated
try:
    raise Exception("Forbidden: user is deactivated")
except Exception as e:
    handle_telegram_error(e, 7113462677, "БЛОК 3")

# Тест 4: інша помилка
try:
    raise Exception("Internal Server Error")
except Exception as e:
    handle_telegram_error(e, 7113462677, "БЛОК 4")

print("=" * 60)
print("✅ ТЕСТИ ЗАВЕРШЕНІ")
print("=" * 60)
