"""
Тестовий скрипт для ручного запуску синхронізації
"""

import asyncio
import sys
import logging
from pathlib import Path

# Додаємо шлях до проекту
sys.path.insert(0, str(Path(__file__).parent))

from database.full_sync import FullDatabaseSync

# Налаштування логування
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def main():
    logger.info("🚀 Запуск тестової синхронізації...")
    
    sync = FullDatabaseSync()
    
    try:
        # Запускаємо повну синхронізацію
        result = await sync.sync_all()
        
        if result:
            logger.info("✅ Синхронізація успішна!")
            logger.info(f"📊 Результат: {result}")
        else:
            logger.error("❌ Синхронізація не вдалася")
            
    except Exception as e:
        logger.error(f"❌ Помилка: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
