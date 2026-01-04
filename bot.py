from dotenv import load_dotenv
import logging
import aiogram
import asyncio
from aiogram import Dispatcher, Bot, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from app.handlers import router
from app.yamato_funnel import yamato_router, restore_funnel_on_startup  # 🔥 Додаємо воронку Yamato + відновлення
from app.admin_panel import admin_router  # 🔧 Адмін-панель
import os
import sys
import ctypes
from datetime import datetime
from aiogram.fsm.storage.memory import MemoryStorage
from app.middlewares import MenuMiddleware
from database.models import async_main
from app.listener import PaymentListener
from app.asheduler import UserExpirationScheduler, UserNotification
from app.trackerusdt import PaymentTrackerUSDT
from console_fix import setup_stable_console

# 🔥 Supabase Integration
try:
    from database.sync_to_supabase import supabase_sync
    SUPABASE_AVAILABLE = True
    logging.info("✅ Supabase sync module loaded")
except ImportError as e:
    SUPABASE_AVAILABLE = False
    logging.warning(f"⚠️ Supabase sync not available: {e}")

# from bot_sync import init_sync_service, sync_user_subscription, sync_user_data 
load_dotenv()
TTOKEN = os.getenv("ttoken")

async def keep_alive(bot: Bot):
    """Поддерживает бота активным и проверяет его статус"""
    consecutive_failures = 0
    max_failures = 3
    
    while True:
        try:
            await asyncio.sleep(30)  # Каждые 30 секунд
            
            # Проверяем, что бот действительно отвечает
            try:
                me = await asyncio.wait_for(bot.get_me(), timeout=5.0)
                print(f"💓 Main bot keep-alive OK: @{me.username} ({datetime.now().strftime('%H:%M:%S')})")
                consecutive_failures = 0  # Сбрасываем счетчик при успехе
            except asyncio.TimeoutError:
                consecutive_failures += 1
                print(f"⚠️ Main bot keep-alive timeout ({consecutive_failures}/{max_failures})")
                if consecutive_failures >= max_failures:
                    print(f"❌ Main bot не отвечает {max_failures} раз подряд!")
                    break
            except Exception as check_error:
                consecutive_failures += 1
                print(f"⚠️ Main bot keep-alive check error ({consecutive_failures}/{max_failures}): {check_error}")
                if consecutive_failures >= max_failures:
                    break
                    
        except asyncio.CancelledError:
            print("🛑 Main bot keep-alive cancelled")
            break
        except Exception as e:
            print(f"❌ Main bot keep-alive error: {e}")
            break



async def main():
    """Main bot entry point"""
    print(f"🤖 Starting main Telegram bot at {datetime.now().strftime('%H:%M:%S')}")
    
    # Настройка консоли для предотвращения зависания
    setup_stable_console()
    
    # Check token
    if not TTOKEN:
        raise ValueError("❌ Telegram token (ttoken) not found in environment variables")
    
    # Test bot before starting
    try:
        test_bot = Bot(token=TTOKEN)
        me = await test_bot.get_me()
        print(f"✅ Bot @{me.username} (ID: {me.id}) token verified")
        await test_bot.session.close()
    except Exception as e:
        print(f"❌ Bot token test failed: {e}")
        raise
    
    # Initialize database
    await async_main()
    
    # 🔥 Initialize Supabase Sync
    if SUPABASE_AVAILABLE and os.getenv("ENABLE_SUPABASE_SYNC", "false").lower() == "true":
        try:
            await supabase_sync.start()
            logging.info("✅ Supabase sync service started")
            
            # Виконати початкову синхронізацію
            await supabase_sync.sync_all()
            logging.info("✅ Initial Supabase sync completed")
        except Exception as e:
            logging.error(f"❌ Failed to start Supabase sync: {e}")
    else:
        logging.info("ℹ️  Supabase sync is disabled")
    
    # Initialize bot synchronization service (commented out for now)
    # await init_sync_service()
    # print("🔄 Bot synchronization service initialized")
    
    # Create bot and dispatcher with default session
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
    
    # Create schedulers
    scheduler = UserExpirationScheduler(bot)
    scheduler_notification = UserNotification(bot)
    
    # Register routers in priority order
    dp.include_router(yamato_router)  # 🔥 Yamato воронка (highest priority)
    dp.include_router(admin_router)   # 🔧 Адмін-панель
    dp.include_router(router)         # General handlers
    
    # Clear webhook and updates
    await bot.delete_webhook(drop_pending_updates=True)
    
    # Restore funnel progress
    logging.info("🔄 Відновлення прогресу воронки...")
    await restore_funnel_on_startup(bot)
    logging.info("✅ Прогрес воронки відновлено")
    
    # Initialize payment systems
    payment_listener = PaymentListener(bot)
    await payment_listener.start()
    bot.payment_listener = payment_listener
    
    payment_tracker = PaymentTrackerUSDT(wallet="address")
    payment_tracker.start()
    bot.session.payment_tracker = payment_tracker
    
    try:
        # Start all services
        logging.info("🚀 Starting Telegram bot services...")
        await scheduler.start()
        await scheduler_notification.start()
        
        # Add periodic health check with deadlock detection
        async def health_check():
            try:
                # Quick timeout for health check
                me = await asyncio.wait_for(bot.get_me(), timeout=10.0)
                print(f"🔄 Main bot health check passed: {me.username}")
                return True
            except asyncio.TimeoutError:
                print(f"⚠️ Main bot health check timeout - possible deadlock")
                return False
            except Exception as e:
                print(f"❌ Main bot health check failed: {e}")
                return False
        
        # Schedule health checks every 2 minutes with deadlock recovery
        async def periodic_health_check():
            failed_checks = 0
            while True:
                try:
                    is_healthy = await health_check()
                    if not is_healthy:
                        failed_checks += 1
                        print(f"⚠️ Health check failed {failed_checks}/3")
                        if failed_checks >= 3:
                            print(f"🔄 Restarting polling due to repeated failures...")
                            # Force restart polling
                            raise Exception("Bot appears to be deadlocked")
                    else:
                        failed_checks = 0
                    
                    await asyncio.sleep(120)  # 2 minutes
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    print(f"Health check error: {e}")
                    failed_checks += 1
                    await asyncio.sleep(30)  # Retry in 30 seconds
        
        # Start health check task
        health_task = asyncio.create_task(periodic_health_check())
        
        # Start polling with enhanced error handling
        logging.info("✅ Telegram bot ready to receive messages")
        
        polling_task = None
        keep_alive_task = None
        
        async def start_polling_with_restart():
            nonlocal polling_task
            retry_count = 0
            max_retries = 10
            
            while retry_count < max_retries:
                try:
                    print(f"🚀 Starting polling (attempt {retry_count + 1})...")
                    
                    # Configure polling parameters
                    polling_task = asyncio.create_task(
                        dp.start_polling(
                            bot, 
                            handle_signals=False,
                            allowed_updates=["message", "callback_query", "inline_query"],
                            drop_pending_updates=True,
                            timeout=30,
                            request_timeout=10
                        )
                    )
                    await polling_task
                    break  # Normal exit
                except asyncio.CancelledError:
                    print(f"🛑 Polling cancelled")
                    break
                except Exception as e:
                    retry_count += 1
                    error_msg = str(e).lower()
                    
                    if "conflict" in error_msg or "terminated by other getupdates" in error_msg:
                        print(f"⚠️ Bot conflict detected - another instance might be running")
                        wait_time = 30  # Longer wait for conflicts
                    else:
                        print(f"❌ Polling error (attempt {retry_count}/{max_retries}): {e}")
                        wait_time = min(5 * retry_count, 30)  # Progressive backoff
                    
                    # Cancel current polling task if it exists
                    if polling_task and not polling_task.done():
                        polling_task.cancel()
                        try:
                            await polling_task
                        except asyncio.CancelledError:
                            pass
                    
                    if retry_count < max_retries:
                        print(f"⏳ Retrying in {wait_time} seconds...")
                        await asyncio.sleep(wait_time)
                    else:
                        print(f"❌ Max retries reached, giving up")
                        raise
        
        try:
            # Запускаем keep-alive в фоне
            keep_alive_task = asyncio.create_task(keep_alive(bot))
            print("💓 Main bot keep-alive task started")
            
            # Start polling with restart capability
            await start_polling_with_restart()
    finally:
        # Cleanup on shutdown
        logging.info("🧹 Cleaning up Telegram bot resources...")
        
        # Stop Supabase sync
        if SUPABASE_AVAILABLE and os.getenv("ENABLE_SUPABASE_SYNC", "false").lower() == "true":
            try:
                await supabase_sync.stop()
                logging.info("✅ Supabase sync stopped")
            except Exception as e:
                logging.error(f"❌ Error stopping Supabase sync: {e}")
        
        try:
            await scheduler.stop()
            logging.info("✅ Scheduler stopped")
        except Exception as e:
            logging.error(f"❌ Error stopping scheduler: {e}")
        
        health_task.cancel()
        
    except Exception as e:
        logging.error(f"❌ Error in Telegram bot: {e}")
        raise
    finally:
        # Cleanup on shutdown
        logging.info("🧹 Cleaning up Telegram bot resources...")
        try:
            await scheduler.stop()
            logging.info("✅ Scheduler stopped")
        except Exception as e:
            logging.error(f"❌ Error stopping scheduler: {e}")
            
        try:
            await scheduler_notification.stop()
            logging.info("✅ Notification scheduler stopped")
        except Exception as e:
            logging.error(f"❌ Error stopping notification scheduler: {e}")
            
        try:
            await payment_listener.stop()
            logging.info("✅ Payment listener stopped")
        except Exception as e:
            logging.error(f"❌ Error stopping payment listener: {e}")
        
        try:
            await bot.session.close()
            logging.info("✅ Bot session closed")
        except Exception as e:
            logging.error(f"❌ Error closing bot session: {e}")
            
        logging.info("👋 Telegram bot cleanup complete")
        
        try:
            if hasattr(bot.session, 'payment_tracker'):
                await bot.session.payment_tracker.close()
                logging.info("✅ Payment tracker closed")
        except Exception as e:
            logging.error(f"❌ Error closing payment tracker: {e}")
        
        try:
            await bot.session.close()
            logging.info("✅ Bot session closed")
        except Exception as e:
            logging.error(f"❌ Error closing bot session: {e}")
            
        logging.info("✅ Telegram bot cleanup completed")

if __name__=="__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("exit")
    except Exception as e:
        print(f"main loop = {e}")

