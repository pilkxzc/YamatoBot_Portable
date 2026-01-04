"""
[PAYMENT] Yamato Payment Bot
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Платіжний бот для обробки оплат та підписок
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

# Ensure repository root is on sys.path so imports like `from app...` work
import sys
import signal
import ctypes
from pathlib import Path
from datetime import datetime
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
import logging
import aiogram
import asyncio
from aiogram import Dispatcher, Bot, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from app.handlers_clean import router
import os

# Global shutdown event - AFTER asyncio import
shutdown_event = asyncio.Event()

async def keep_alive(bot: Bot):
    """Поддерживает бота активным и проверяет его статус"""
    consecutive_failures = 0
    max_failures = 3
    
    while not shutdown_event.is_set():
        try:
            await asyncio.sleep(30)  # Каждые 30 секунд
            
            # Проверяем, что бот действительно отвечает
            try:
                me = await asyncio.wait_for(bot.get_me(), timeout=5.0)
                print(f"[PAYMENT]💓 Payment bot keep-alive OK: @{me.username} ({datetime.now().strftime('%H:%M:%S')})")
                consecutive_failures = 0  # Сбрасываем счетчик при успехе
            except asyncio.TimeoutError:
                consecutive_failures += 1
                print(f"[WARNING] Payment bot keep-alive timeout ({consecutive_failures}/{max_failures})")
                if consecutive_failures >= max_failures:
                    print(f"[ERROR] Payment bot не отвечает {max_failures} раз подряд!")
                    break
            except Exception as check_error:
                consecutive_failures += 1
                print(f"[WARNING] Payment bot keep-alive check error ({consecutive_failures}/{max_failures}): {check_error}")
                if consecutive_failures >= max_failures:
                    break
                    
        except asyncio.CancelledError:
            print("🛑 Payment bot keep-alive cancelled")
            break
        except Exception as e:
            print(f"[ERROR] Payment bot keep-alive error: {e}")
            break

def signal_handler(signum, frame):
    print(f"[PAYMENT] Payment bot received signal {signum}, initiating graceful shutdown...")
    shutdown_event.set()

# Register signal handlers after imports
signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)
from datetime import datetime
from aiogram.fsm.storage.memory import MemoryStorage
from app.middlewares import MenuMiddleware
from database.models import async_main
from app.listener import PaymentListener
from app.asheduler import UserExpirationScheduler, UserNotification
from app.trackerusdt import PaymentTrackerUSDT

# Import console fix from parent directory
import sys
sys.path.append('..')
from console_fix import setup_stable_console
from shared_config import BOT_CONFIG 

# ════════════════════════════════════════════════════════════════
# 🔧 CONFIGURATION
# ════════════════════════════════════════════════════════════════

# Load .env from parent directory
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(env_path)

# Use separate token for payment bot
TTOKEN = os.getenv("ttoken_payment") or os.getenv("ttoken")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('yamatopay_detailed.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

# Enable DEBUG logging for aiogram to see all events
logging.getLogger("aiogram").setLevel(logging.DEBUG)
logging.getLogger("aiogram.event").setLevel(logging.DEBUG)

# ════════════════════════════════════════════════════════════════
# [START] MAIN BOT FUNCTION
# ════════════════════════════════════════════════════════════════

async def main():
    """Initialize and run the payment bot"""
    
    logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    logger.info("[PAYMENT] Yamato Payment Bot Starting...")
    logger.info(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    # Настройка консоли для предотвращения зависания
    setup_stable_console()
    
    # Validate token
    if not TTOKEN:
        logger.error("[ERROR] No Telegram token found! Check ttoken or ttoken_payment in .env")
        return
    
    logger.info(f"[OK] Using token: {TTOKEN[:10]}...")
    
    # ────────────────────────────────────────────────────────────
    # 🔧 Initialize Database
    # ────────────────────────────────────────────────────────────
    logger.info("[DATABASE]  Initializing database...")
    await async_main()
    logger.info("[OK] Database ready")
    
    # Initialize bot synchronization service (commented out for now)
    # await init_sync_service()
    # logger.info("[SYNC] Bot synchronization service initialized")
    
    # ────────────────────────────────────────────────────────────
    # 🤖 Initialize Bot
    # ────────────────────────────────────────────────────────────
    logger.info("🤖 Creating bot instance...")
    
    bot = Bot(
        token=TTOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    # Configure connection pool settings
    if hasattr(bot.session, '_connector'):
        bot.session._connector._limit = 100
        bot.session._connector._limit_per_host = 30
        bot.session._connector._keepalive_timeout = 30
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    logger.info("[OK] Bot instance created")
    
    # ────────────────────────────────────────────────────────────
    # [SCHEDULE] Initialize Schedulers
    # ────────────────────────────────────────────────────────────
    logger.info("[SCHEDULE] Setting up schedulers...")
    scheduler = UserExpirationScheduler(bot)
    scheduler_notification = UserNotification(bot)
    logger.info("[OK] Schedulers configured")
    
    # ────────────────────────────────────────────────────────────
    # 🔌 Setup Handlers and Middleware
    # ────────────────────────────────────────────────────────────
    logger.info("🔌 Connecting handlers and middleware...")
    
    # Підключаємо middleware правильно
    dp.message.middleware.register(MenuMiddleware())
    dp.callback_query.middleware.register(MenuMiddleware())
    
    # Підключаємо роутери
    dp.include_router(router)
    
    # Очищаємо webhook
    await bot.delete_webhook(drop_pending_updates=True)
    
    logger.info("[OK] Handlers and middleware connected")
    
    # Тестуємо бота
    logger.info("🧪 Testing bot configuration...")
    me = await bot.get_me()
    logger.info(f"[OK] Bot @{me.username} (ID: {me.id}) is ready")
    
    # ────────────────────────────────────────────────────────────
    # [MONEY] Initialize Payment Systems
    # ────────────────────────────────────────────────────────────
    logger.info("[MONEY] Starting payment listeners...")
    payment_listener = PaymentListener(bot)
    await payment_listener.start()
    logger.info("[OK] Payment listener started")
    
    logger.info("🪙 Starting USDT tracker...")
    payment_tracker = PaymentTrackerUSDT(wallet="address")
    payment_tracker.start()
    bot.session.payment_tracker = payment_tracker
    logger.info("[OK] USDT tracker started")
    
    # ────────────────────────────────────────────────────────────
    # [TARGET] Start Bot Polling
    # ────────────────────────────────────────────────────────────
    try:
        logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        logger.info("[TARGET] Starting schedulers...")
        await scheduler.start()
        await scheduler_notification.start()
        logger.info("[OK] Schedulers running")
        
        logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        logger.info("[START] Bot is ready! Starting polling...")
        logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        
        # Add periodic health check with deadlock detection
        async def health_check():
            try:
                # Quick timeout for health check
                me = await asyncio.wait_for(bot.get_me(), timeout=10.0)
                logger.info(f"[SYNC] Payment bot health check passed: {me.username}")
                return True
            except asyncio.TimeoutError:
                logger.warning(f"[WARNING] Payment bot health check timeout - possible deadlock")
                return False
            except Exception as e:
                logger.error(f"[ERROR] Payment bot health check failed: {e}")
                return False
        
        # Schedule health checks every 5 minutes
        async def periodic_health_check():
            while not shutdown_event.is_set():
                try:
                    await health_check()
                    await asyncio.sleep(300)  # 5 minutes
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    logger.error(f"Health check error: {e}")
                    await asyncio.sleep(60)
        
        # Start health check task
        health_task = asyncio.create_task(periodic_health_check())
        
        # Start polling with auto-restart on connection errors
        polling_task = None
        
        async def start_polling_with_restart():
            nonlocal polling_task
            retry_count = 0
            max_retries = 5
            
            while not shutdown_event.is_set() and retry_count < max_retries:
                try:
                    logger.info(f"[START] Starting polling (attempt {retry_count + 1})...")
                    polling_task = asyncio.create_task(dp.start_polling(bot, handle_signals=False))
                    await polling_task
                    break  # Normal exit
                except asyncio.CancelledError:
                    logger.info(f"🛑 Polling cancelled")
                    break
                except Exception as e:
                    retry_count += 1
                    logger.error(f"[ERROR] Polling error (attempt {retry_count}/{max_retries}): {e}")
                    
                    # Cancel current polling task if it exists
                    if polling_task and not polling_task.done():
                        polling_task.cancel()
                        try:
                            await polling_task
                        except asyncio.CancelledError:
                            pass
                    
                    if retry_count < max_retries and not shutdown_event.is_set():
                        wait_time = min(10 * retry_count, 60)  # Exponential backoff
                        logger.info(f"⏳ Retrying in {wait_time} seconds...")
                        await asyncio.sleep(wait_time)
                    else:
                        logger.error(f"[ERROR] Max retries reached or shutdown requested")
                        break
        
        try:
            # Запускаем keep-alive в фоне
            keep_alive_task = asyncio.create_task(keep_alive(bot))
            logger.info("[PAYMENT]💓 Payment keep-alive task started")
            
            # Start polling with restart capability
            await start_polling_with_restart()
        finally:
            # Останавливаем keep-alive при завершении
            if 'keep_alive_task' in locals() and keep_alive_task and not keep_alive_task.done():
                keep_alive_task.cancel()
                try:
                    await keep_alive_task
                except asyncio.CancelledError:
                    pass
        
        health_task.cancel()
        
    except KeyboardInterrupt:
        logger.info("\n[WARNING]  Received shutdown signal...")
    except Exception as e:
        logger.error(f"[ERROR] Error in main loop: {e}", exc_info=True)
    finally:
        # ────────────────────────────────────────────────────────
        # [CLEANUP] Cleanup
        # ────────────────────────────────────────────────────────
        logger.info("[CLEANUP] Cleaning up...")
        await scheduler.stop()
        await payment_listener.stop()
        await bot.session.close()
        if hasattr(bot.session, 'payment_tracker'):
            await bot.session.payment_tracker.close()
        logger.info("[OK] Cleanup complete")
        logger.info("👋 Goodbye!")

# ════════════════════════════════════════════════════════════════
# 🎬 ENTRY POINT
# ════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Bot stopped by user")
    except Exception as e:
        logger.error(f"💥 Fatal error: {e}", exc_info=True)

