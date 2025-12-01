"""
🔗 Shared Database Configuration
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Конфігурація спільної бази даних для синхронізації між ботами
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Shared database path - все боти використовують одну базу
SHARED_DB_PATH = "db.sqlite3"  # Main database in root
SHARED_DB_URL = f"sqlite+aiosqlite:///{SHARED_DB_PATH}"

# Redis configuration for bot synchronization
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)

if REDIS_PASSWORD:
    REDIS_URL = f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}"
else:
    REDIS_URL = f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}"

# Bot synchronization channels
SUBSCRIPTION_SYNC_CHANNEL = "bot_subscription_sync"
USER_SYNC_CHANNEL = "bot_user_sync"
PAYMENT_SYNC_CHANNEL = "bot_payment_sync"

# Shared configuration
BOT_CONFIG = {
    "database_url": SHARED_DB_URL,
    "redis_url": REDIS_URL,
    "sync_channels": {
        "subscriptions": SUBSCRIPTION_SYNC_CHANNEL,
        "users": USER_SYNC_CHANNEL,
        "payments": PAYMENT_SYNC_CHANNEL
    }
}

print(f"[CONFIG] Shared database: {SHARED_DB_PATH}")
print(f"[CONFIG] Redis URL: {REDIS_URL}")
print(f"[CONFIG] Sync channels configured: {len(BOT_CONFIG['sync_channels'])}")