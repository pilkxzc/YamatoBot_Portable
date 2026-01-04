"""
🔗 SUPABASE CONFIGURATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Конфігурація підключення до Supabase
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import os
from dotenv import load_dotenv
import logging

load_dotenv()

logger = logging.getLogger(__name__)

# Supabase Configuration
SUPABASE_URL = "https://coguelxapskhyrtedexe.supabase.co"
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "sb_publishable_nUcgZSJFylhjxX5uve1VNw_d-Q51x-9")

# Database connection string (PostgreSQL через Supabase)
SUPABASE_DB_URL = f"postgresql://postgres:[YOUR-PASSWORD]@db.coguelxapskhyrtedexe.supabase.co:5432/postgres"

# Налаштування SQLAlchemy для Supabase
SUPABASE_ENGINE_CONFIG = {
    "pool_size": 10,
    "max_overflow": 20,
    "pool_timeout": 30,
    "pool_recycle": 3600,
    "pool_pre_ping": True,
    "echo": False,
}

logger.info(f"[OK] Supabase config loaded: {SUPABASE_URL}")
