import asyncio
import logging
import sys
import signal
import ctypes
from pathlib import Path
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Import bots
from app.redis_client import create_redis_client
import bot  # Telegram bot
from discord.dis_bot import main as discord_main  # Discord bot
# from discord.dis_bot_stub import main as discord_main  # Discord bot stub
sys.path.append('yamatopay')
from yamatopay.bot import main as yamatopay_main  # YamatoPay bot
from console_fix import setup_stable_console

# Global shutdown event
shutdown_event = asyncio.Event()

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logger.info(f"🛑 Received signal {signum}, initiating graceful shutdown...")
    shutdown_event.set()

async def run_telegram_bot():
    """Run the Telegram bot"""
    try:
        logger.info("[START] Starting Telegram bot...")
        await bot.main()
    except Exception as e:
        logger.error(f"[ERROR] Error in Telegram bot: {e}", exc_info=True)
        raise

async def run_discord_bot_with_restart():
    """Run the Discord bot with automatic restart capability"""
    max_retries = 5
    retry_count = 0
    base_delay = 5  # Start with 5 seconds
    
    while retry_count < max_retries and not shutdown_event.is_set():
        try:
            logger.info(f"[START] Starting Discord bot (attempt {retry_count + 1}/{max_retries})...")
            await discord_main()
            
            # If we reach here, it means the bot exited normally
            logger.info("[OK] Discord bot exited normally")
            break
            
        except Exception as e:
            retry_count += 1
            wait_time = base_delay * (2 ** (retry_count - 1))  # Exponential backoff
            
            logger.error(f"[ERROR] Discord bot failed (attempt {retry_count}/{max_retries}): {e}")
            
            if retry_count < max_retries and not shutdown_event.is_set():
                logger.info(f"⏳ Retrying Discord bot in {wait_time} seconds...")
                await asyncio.sleep(wait_time)
            else:
                if retry_count >= max_retries:
                    logger.error("💀 Discord bot max retries reached, giving up")
                else:
                    logger.info("🛑 Discord bot shutdown requested")
                break

async def run_yamatopay_bot():
    """Run YamatoPay bot with auto-restart"""
    retry_count = 0
    max_retries = 3
    base_delay = 10
    
    while not shutdown_event.is_set() and retry_count < max_retries:
        try:
            logger.info(f"[START] Starting YamatoPay bot (attempt {retry_count + 1}/{max_retries})...")
            await yamatopay_main()
            
            # If we reach here, it means the bot exited normally
            logger.info("[OK] YamatoPay bot exited normally")
            break
            
        except Exception as e:
            retry_count += 1
            wait_time = base_delay * (2 ** (retry_count - 1))  # Exponential backoff
            
            logger.error(f"[ERROR] YamatoPay bot failed (attempt {retry_count}/{max_retries}): {e}")
            
            if retry_count < max_retries and not shutdown_event.is_set():
                logger.info(f"⏳ Retrying YamatoPay bot in {wait_time} seconds...")
                await asyncio.sleep(wait_time)
            else:
                if retry_count >= max_retries:
                    logger.error("💀 YamatoPay bot max retries reached, giving up")
                else:
                    logger.info("🛑 YamatoPay bot shutdown requested")
                break

async def run_discord_bot():
    """Run the Discord bot (legacy function for compatibility)"""
    try:
        logger.info("[START] Starting Discord bot...")
        await discord_main()
    except Exception as e:
        logger.error(f"[ERROR] Error in Discord bot: {e}", exc_info=True)
        raise

async def main():
    """Main entry point"""
    # Setup console to prevent hanging
    setup_stable_console()
    
    # Register signal handlers
    if sys.platform != "win32":
        signal.signal(signal.SIGTERM, signal_handler)
        signal.signal(signal.SIGINT, signal_handler)
    else:
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGBREAK, signal_handler)
    
    telegram_task = None
    discord_task = None
    yamatopay_task = None
    
    try:
        logger.info("[START] Starting Yamato Bot Ecosystem...")
        logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        logger.info("🤖 Main Telegram Bot")
        logger.info("📡 Discord Invite Bot")
        logger.info("[PAYMENT] YamatoPay Bot")
        logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        
        # Create tasks for all three bots
        telegram_task = asyncio.create_task(run_telegram_bot())
        discord_task = asyncio.create_task(run_discord_bot_with_restart())
        yamatopay_task = asyncio.create_task(run_yamatopay_bot())
        
        # Print startup message
        print("\n" + "="*50)
        print("🤖 Yamato Bot Ecosystem")
        print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*50 + "\n")
        
        # Wait for all tasks to complete or shutdown signal
        done, pending = await asyncio.wait(
            [telegram_task, discord_task, yamatopay_task, asyncio.create_task(shutdown_event.wait())],
            return_when=asyncio.FIRST_COMPLETED
        )
        
        # If shutdown was triggered, cancel pending tasks
        if shutdown_event.is_set():
            logger.info("🛑 Shutdown signal received, cancelling tasks...")
            for task in pending:
                task.cancel()
        else:
            # One of the bot tasks completed unexpectedly
            for task in done:
                if task != asyncio.current_task():
                    try:
                        await task  # This will raise if there was an exception
                    except Exception as e:
                        logger.error(f"💥 Bot task failed unexpectedly: {e}", exc_info=True)
        
        # Wait for cancelled tasks to complete
        await asyncio.gather(*pending, return_exceptions=True)
        
    except KeyboardInterrupt:
        logger.info("\n[WARNING] Received shutdown signal. Stopping bots...")
    except Exception as e:
        logger.error(f"[ERROR] Fatal error: {e}", exc_info=True)
        raise
    finally:
        # Cleanup
        logger.info("[CLEANUP] Cleaning up...")
        
        # Cancel all remaining tasks
        if telegram_task and not telegram_task.done():
            telegram_task.cancel()
        if discord_task and not discord_task.done():
            discord_task.cancel()
        if yamatopay_task and not yamatopay_task.done():
            yamatopay_task.cancel()
            
        # Wait for tasks with timeout
        tasks = [t for t in [telegram_task, discord_task, yamatopay_task] if t and not t.done()]
        if tasks:
            try:
                await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), timeout=15)
            except asyncio.TimeoutError:
                logger.warning("[WARNING] Some tasks did not complete within timeout")
                
        logger.info("[OK] Shutdown complete")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except Exception as e:
        logger.error(f"💥 Fatal error: {e}", exc_info=True)
        sys.exit(1)