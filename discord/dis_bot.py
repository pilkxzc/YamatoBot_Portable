import asyncio
import json
import os
import sys
import signal
import logging
from pathlib import Path

# Fix encoding issues for Windows
if sys.platform == "win32":
    os.system('chcp 65001 >nul 2>&1')
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except:
        pass

# When running this file directly from the `discord/` folder, Python's
# import path may not include the repository root. Ensure the project root
# is present so `from app...` imports work whether run as a module or a script.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Import console fix
try:
    from console_fix import setup_stable_console
    setup_stable_console()
except:
    pass

# Setup graceful shutdown flag
shutdown_flag = asyncio.Event()

def safe_print(text):
    """Safe printing with encoding fallback"""
    try:
        print(text)
    except UnicodeEncodeError:
        # Fallback to ASCII with replacement
        safe_text = text.encode('ascii', errors='replace').decode('ascii')
        print(safe_text)

def signal_handler(signum, frame):
    safe_print(f"[DISCORD] Bot received signal {signum}, initiating graceful shutdown...")
    shutdown_flag.set()

# Register signal handlers for graceful shutdown
signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)
from datetime import datetime, timedelta
from typing import Optional
import aiosqlite

from dotenv import load_dotenv
load_dotenv()
import discord
from discord.ext import commands
from sqlalchemy import BigInteger, Integer, String, create_engine, select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from app.redis_client import create_redis_client


# ============= Database Models =============
class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id = mapped_column(BigInteger, unique=True)
    name: Mapped[str] = mapped_column(String(25), nullable=True)
    code: Mapped[str] = mapped_column(String(25), unique=True)
    url: Mapped[str] = mapped_column(String(35))
    uses = mapped_column(Integer, default=0)


# ============= Configuration =============
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
DISCORD_CHANNEL_ID_STR = os.getenv("DISCORD_CHANNEL_ID")
GUILD_ID = int(DISCORD_CHANNEL_ID_STR) if DISCORD_CHANNEL_ID_STR else None
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_CHANNEL = "discord_invite"  # Має співпадати з REDIS_INVITE_DISCORD в listener.py

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Debug info
print(f"🔧 Redis configuration:")
print(f"   Host: {REDIS_HOST}")
print(f"   Port: {REDIS_PORT}")
print(f"   Channel: {REDIS_CHANNEL}")

REDIS_URL_DISCORD = "redis_url_discord"
DATABASE_URL = "sqlite+aiosqlite:///./discord_bot.db"


# ============= Bot Setup =============
intents = discord.Intents.default()
intents.members = True
intents.invites = True

bot = commands.Bot(command_prefix="!", intents=intents)

# Database engine
engine = create_async_engine(DATABASE_URL, echo=True)
async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# Redis client (can be real redis.asyncio.Redis or fakeredis.FakeRedis)
redis_client: Optional[object] = None


# ============= Database Functions =============
async def init_db():
    """Initialize database tables"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_user_by_tg_id(session: AsyncSession, tg_id: int) -> Optional[User]:
    """Get user by telegram ID"""
    result = await session.execute(select(User).where(User.tg_id == tg_id))
    return result.scalar_one_or_none()


async def get_user_by_code(session: AsyncSession, code: str) -> Optional[User]:
    """Get user by invite code"""
    result = await session.execute(select(User).where(User.code == code))
    return result.scalar_one_or_none()


async def create_user(session: AsyncSession, tg_id: int, code: str, url: str) -> User:
    result = await session.execute(select(User).where(User.tg_id == tg_id))
    user = result.scalar_one_or_none()
    if user:
        user.code = code
        user.url = url
    else:
        user = User(tg_id=tg_id, code=code, url=url, uses=0)
        session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def update_user_name(session: AsyncSession, user: User, name: str):
    """Update user name"""
    user.name = name
    await session.commit()


async def update_user_uses(session: AsyncSession, user: User, uses: int):
    """Update invite uses count"""
    user.uses = uses
    await session.commit()


async def delete_user(session: AsyncSession, user: User):
    """Delete user from database"""
    await session.delete(user)
    await session.commit()


# ============= Redis Functions =============
async def send_redis_message(tg_id: int, invite_url: str):
    """Send invite URL back to Redis"""
    message = {
        "tg_id": tg_id,
        "invite_url": invite_url
    }
    await redis_client.publish(REDIS_URL_DISCORD, json.dumps(message))


async def check_redis_status():
    """Періодично перевіряє стан Redis з'єднання"""
    while True:
        try:
            await asyncio.sleep(30)  # Перевіряємо кожні 30 секунд
            if redis_client:
                await redis_client.ping()
                safe_print("[REDIS] Connection check: OK")
            else:
                safe_print("[REDIS] Client is None")
        except Exception as e:
            safe_print(f"[REDIS] Connection check failed: {e}")

async def listen_redis():
    """Listen to Redis pub/sub for commands"""
    global redis_client
    
    while True:  # Додаємо цикл для автоматичного перепідключення
        try:
            if not redis_client:
                redis_client = await create_redis_client()
                safe_print("[REDIS] Created new Redis client")
            
            pubsub = redis_client.pubsub()
            
            # Перевіряємо з'єднання з Redis
            try:
                await redis_client.ping()
                safe_print("[REDIS] Connection test successful (ping)")
            except Exception as e:
                safe_print(f"[REDIS] Connection test failed: {e}")
                # Пробуємо перестворити клієнта
                redis_client = await create_redis_client()
                pubsub = redis_client.pubsub()
                safe_print("[REDIS] Recreated Redis client after failure")
            
            print(f"[SYNC] Subscribing to channel: {REDIS_CHANNEL}")
            await pubsub.subscribe(REDIS_CHANNEL)
            
            print(f"🔴 Redis listener started:")
            print(f"   Channel: {REDIS_CHANNEL}")
            print(f"   Redis type: {'fakeredis' if 'FakeRedis' in str(type(redis_client)) else 'real Redis'}")
            print(f"   Pubsub type: {type(pubsub)}")
            
            # Start status checker
            status_task = asyncio.create_task(check_redis_status())
            
            print("\n[INFO] Waiting for messages...\n")
            
            async for message in pubsub.listen():
                print(f"\n📨 Redis message received:")
                print(f"   Type: {message['type']}")
                print(f"   Channel: {message.get('channel', 'N/A')}")
                print(f"   Pattern: {message.get('pattern', 'N/A')}")
                
                if message["type"] == "message":
                    try:
                        data = json.loads(message["data"])
                        print(f"_______________________")
                        print(f"📩 Розшифроване повідомлення:")
                        print(json.dumps(data, indent=2, ensure_ascii=False))
                        command = data.get("command")
                        tg_id = data.get("tg_id")
                        
                        print(f"   Command: {command}")
                        print(f"   TG ID: {tg_id}")
                        
                        if command == "new":
                            # Create new invite
                            max_age = data.get("max_age", 0)  # 0 = never expires
                            await handle_new_invite(tg_id, max_age)
                            
                        elif command == "delete":
                            # Delete user
                            await handle_delete_user(tg_id)
                            
                    except Exception as e:
                        print(f"[ERROR] Error processing Redis message: {e}")
                        
        except asyncio.CancelledError:
            print("[WARNING] Redis listener task was cancelled")
            break
        except Exception as e:
            print(f"[ERROR] Redis listener error: {e}")
            print("[SYNC] Reconnecting in 5 seconds...")
            await asyncio.sleep(5)  # Чекаємо 5 секунд перед перепідключенням
            continue
        finally:
            # Clean up
            try:
                if 'status_task' in locals():
                    status_task.cancel()
                if 'pubsub' in locals():
                    await pubsub.unsubscribe()
                    await pubsub.close()
            except Exception as e:
                print(f"[ERROR] Error during cleanup: {e}")


async def handle_new_invite(tg_id: int, max_age: int):
    """Handle new invite creation request"""
    print(f"📥 Отримано запит на створення invite для tg_id={tg_id}, max_age={max_age}")
    
    guild = bot.get_guild(GUILD_ID)
    if not guild:
        print(f"[ERROR] Guild {GUILD_ID} not found")
        return
    
    text_channel = guild.text_channels[0] if guild.text_channels else None
    if not text_channel:
        print("[ERROR] No text channels found")
        return
    
    try:
        # Create ОДНОРАЗОВЕ invite (max_uses=1)
        print(f"[SYNC] Створюю одноразовий Discord invite для tg_id={tg_id}...")
        invite = await text_channel.create_invite(max_age=max_age, max_uses=1)
        print(f"[OK] Discord invite створено: {invite.url}")
        print(f"   - Code: {invite.code}")
        print(f"   - Max Age: {max_age} seconds")
        print(f"   - Max Uses: {invite.max_uses}")
        
        # Save to database
        async with async_session_maker() as session:
            user = await create_user(session, tg_id, invite.code, invite.url)
            print(f"[OK] Created ONE-TIME invite for tg_id={tg_id}:")
            print(f"   - URL: {invite.url}")
            print(f"   - Database saved with code: {user.code}")
        
        # Send back to Redis
        print(f"📤 Відправляю invite URL назад в Redis...")
        await send_redis_message(tg_id, invite.url)
        print(f"[OK] Invite URL відправлено в Redis")
        
    except Exception as e:
        print(f"[ERROR] Error creating invite: {e}")


async def handle_delete_user(tg_id: int):
    """Handle user deletion request"""
    guild = bot.get_guild(GUILD_ID)
    if not guild:
        print(f"[ERROR] Guild {GUILD_ID} not found")
        return
    
    async with async_session_maker() as session:
        user = await get_user_by_tg_id(session, tg_id)
        if not user:
            print(f"[WARNING] User with tg_id={tg_id} not found in database")
            return
        
        # Find and kick member from Discord
        member = None
        if user.name:
            member = discord.utils.get(guild.members, name=user.name)
        
        if member:
            try:
                await member.kick(reason=f"Deleted via Redis command (tg_id={tg_id})")
                print(f"[OK] Kicked user {member.name} (tg_id={tg_id})")
            except Exception as e:
                print(f"[ERROR] Error kicking member: {e}")
        print(f"kick link code = {user.code}")
        invite = await bot.fetch_invite(user.code)
        await invite.delete() 
        # Delete from database
        await delete_user(session, user)
        print(f"[OK] Deleted user from database (tg_id={tg_id})")


# ============= Subscription Check Functions =============
MAIN_DB_PATH = str(ROOT / "db.sqlite3")  # Main bot database with subscriptions

async def get_expired_subscriptions():
    """Get list of tg_ids with expired subscriptions from main database"""
    expired_users = []
    try:
        async with aiosqlite.connect(MAIN_DB_PATH) as db:
            cursor = await db.execute("""
                SELECT tg_id, date_exp, disc_link 
                FROM userpayed 
                WHERE date_exp < datetime('now') 
                AND disc_link IS NOT NULL 
                AND disc_link != ''
            """)
            rows = await cursor.fetchall()
            for row in rows:
                expired_users.append({
                    "tg_id": row[0],
                    "date_exp": row[1],
                    "disc_link": row[2]
                })
    except Exception as e:
        safe_print(f"[ERROR] Failed to get expired subscriptions: {e}")
    return expired_users


async def check_and_kick_expired_subscriptions():
    """Check subscriptions and kick users from Discord if expired"""
    safe_print("\n" + "="*50)
    safe_print("[SUBSCRIPTION CHECK] Starting 24-hour subscription check...")
    safe_print("="*50)
    
    guild = bot.get_guild(GUILD_ID)
    if not guild:
        safe_print(f"[ERROR] Guild {GUILD_ID} not found")
        return
    
    # Get expired subscriptions
    expired_users = await get_expired_subscriptions()
    safe_print(f"[INFO] Found {len(expired_users)} users with expired subscriptions")
    
    kicked_count = 0
    error_count = 0
    
    async with async_session_maker() as session:
        for user_data in expired_users:
            tg_id = user_data["tg_id"]
            disc_link = user_data["disc_link"]
            date_exp = user_data["date_exp"]
            
            safe_print(f"\n[CHECK] Processing tg_id={tg_id}, expired={date_exp}")
            
            # Find user in Discord bot database by tg_id
            user = await get_user_by_tg_id(session, tg_id)
            if not user:
                safe_print(f"[WARNING] User tg_id={tg_id} not found in Discord database")
                continue
            
            # Try to find and kick the member
            member = None
            if user.name:
                member = discord.utils.get(guild.members, name=user.name)
            
            if member:
                try:
                    await member.kick(reason=f"Subscription expired (tg_id={tg_id}, expired={date_exp})")
                    safe_print(f"[OK] Kicked {member.name} (tg_id={tg_id}) - subscription expired")
                    kicked_count += 1
                except discord.errors.Forbidden:
                    safe_print(f"[ERROR] No permission to kick {member.name}")
                    error_count += 1
                except Exception as e:
                    safe_print(f"[ERROR] Failed to kick {member.name}: {e}")
                    error_count += 1
            else:
                safe_print(f"[WARNING] Member not found in Discord for tg_id={tg_id}, name={user.name}")
            
            # Try to delete the invite
            try:
                if user.code:
                    invite = await bot.fetch_invite(user.code)
                    await invite.delete()
                    safe_print(f"[OK] Deleted invite code {user.code}")
            except discord.errors.NotFound:
                safe_print(f"[INFO] Invite code {user.code} already expired/deleted")
            except Exception as e:
                safe_print(f"[WARNING] Could not delete invite: {e}")
            
            # Delete user from Discord bot database
            await delete_user(session, user)
            safe_print(f"[OK] Removed user from Discord database")
    
    safe_print(f"\n{'='*50}")
    safe_print(f"[SUBSCRIPTION CHECK] Completed:")
    safe_print(f"   - Kicked: {kicked_count}")
    safe_print(f"   - Errors: {error_count}")
    safe_print(f"   - Total processed: {len(expired_users)}")
    safe_print(f"{'='*50}\n")


async def subscription_check_scheduler():
    """Run subscription check every 24 hours"""
    # Wait for bot to be ready
    await bot.wait_until_ready()
    
    # Run first check immediately after startup
    safe_print("[SCHEDULER] Running initial subscription check...")
    await check_and_kick_expired_subscriptions()
    
    # Then run every 24 hours
    while not bot.is_closed():
        # Wait 24 hours (86400 seconds)
        await asyncio.sleep(86400)
        
        if not bot.is_closed():
            safe_print("[SCHEDULER] Running scheduled 24-hour subscription check...")
            await check_and_kick_expired_subscriptions()


# ============= Discord Events =============
@bot.event
async def on_ready():
    """Bot is ready"""
    print(f"[OK] Logged in as {bot.user}")
    print(f"[STATS] Guilds: {len(bot.guilds)}")
    print(f"🔗 Target Guild ID: {GUILD_ID}")
    print(f"🔊 Redis channel: {REDIS_CHANNEL}")
    
    # Initialize database
    await init_db()
    
    # Start Redis listener with error handling
    try:
        redis_task = bot.loop.create_task(listen_redis())
        print("[OK] Redis listener task created")
    except Exception as e:
        print(f"[ERROR] Failed to create Redis listener task: {e}")
        return
    
    # Start subscription check scheduler (runs immediately + every 24 hours)
    try:
        subscription_task = bot.loop.create_task(subscription_check_scheduler())
        print("[OK] Subscription check scheduler started (runs every 24 hours)")
    except Exception as e:
        print(f"[ERROR] Failed to start subscription scheduler: {e}")


@bot.event
async def on_disconnect():
    """Handle bot disconnect"""
    print("⚡ Discord bot disconnected")


@bot.event
async def on_member_join(member: discord.Member):
    """Handle new member joining"""
    if member.guild.id != GUILD_ID:
        return
    
    safe_print(f"[MEMBER] New member joined: {member.name}")
    
    # Get all invites
    invites = await member.guild.invites()
    
    async with async_session_maker() as session:
        # Find which invite was used
        for invite in invites:
            user = await get_user_by_code(session, invite.code)
            
            print(f"🔍 Found matching invite: {invite.code}, and uses = {invite.uses}")
            if user and invite.uses > user.uses:
                print(f"🔍 Found matching invite: {invite.code} (uses: {user.uses} -> {invite.uses})")
                
                print(f"dbase: User.uses = {user.uses}") 
                # Check if this is first use
                if user.uses == 0:
                    await update_user_name(session, user, member.name)
                    print(f"[OK] Bound name '{member.name}' to invite {invite.code}")
                    await update_user_uses(session, user, invite.uses)
                    return
                
                await update_user_uses(session, user, invite.uses)
                # Check if name matches
                if user.name == member.name:
                    print(f"[OK] Name matches for {member.name}")
                    return
                else:
                    # Name mismatch - kick user
                    print(f"[WARNING] Name mismatch! Expected '{user.name}', got '{member.name}'")
                    try:
                        await member.kick(reason=f"Name mismatch. Expected: {user.name}")
                        safe_print(f"[KICK] Kicked {member.name} due to name mismatch")
                    except Exception as e:
                        print(f"[ERROR] Error kicking member: {e}")
                    return


# ============= Main =============
async def main():
    """Main entry point"""
    global redis_client
    
    # Guard: check Discord token
    if not DISCORD_TOKEN:
        print("[ERROR] DISCORD_TOKEN is not set in .env. Please add your Discord bot token and try again.")
        return
    
    # Debug: show token info (first/last 4 chars only for security)
    token_preview = f"{DISCORD_TOKEN[:4]}...{DISCORD_TOKEN[-4:]}" if len(DISCORD_TOKEN) > 8 else "TOO_SHORT"
    print(f"🔑 Discord token loaded: {token_preview} (length: {len(DISCORD_TOKEN)})")
    
    # Detailed token format check
    token_parts = DISCORD_TOKEN.count('.')
    print(f"   Token format: {token_parts} dots found (expected: 2 for bot tokens)")
    
    if token_parts != 2:
        print("[WARNING]  WARNING: Token format appears incorrect.")
        print("   Bot tokens have 3 parts separated by dots, like: MTIzNDU2.GaBcDe.AbCdEf-123")
        print()
        print("📋 Можливі причини:")
        print("   1. Ви скопіювали Client Secret замість Bot Token")
        print("   2. Ви скопіювали Webhook Token")
        print("   3. Токен пошкоджений при копіюванні")
        print()
        print("🔧 Як отримати правильний Bot Token:")
        print("   1. Відкрийте https://discord.com/developers/applications")
        print("   2. Виберіть вашу аплікацію")
        print("   3. Перейдіть у розділ 'Bot' (ліва панель)")
        print("   4. Натисніть 'Reset Token' або 'View Token'")
        print("   5. Скопіюйте токен (він має ~70 символів і 2 крапки)")
        print()
        print("Спробую підключитися з поточним токеном...")
        print()
    
    if not GUILD_ID:
        print("[ERROR] DISCORD_CHANNEL_ID is not set in .env or is invalid. Please set it to your Discord server/guild ID.")
        return
    
    # Connect to Redis (real Redis or fakeredis fallback)
    redis_client = await create_redis_client()
    
    try:
        # Start bot
        print(f"[SYNC] Attempting to connect to Discord...")
        
        # Create task for bot and monitoring shutdown event
        async def run_bot():
            try:
                logger.info("[START] Starting Discord bot connection...")
                await bot.start(DISCORD_TOKEN)
            except discord.LoginFailure as e:
                logger.error(f"Discord login failed: {e}")
                raise
            except discord.HTTPException as e:
                logger.error(f"Discord HTTP error: {e}")
                raise
            except Exception as e:
                logger.error(f"Discord bot error: {e}", exc_info=True)
                raise
            finally:
                try:
                    await bot.close()
                    logger.info("Discord bot connection closed")
                except:
                    pass
        
        async def monitor_shutdown():
            await shutdown_flag.wait()
            logger.info("Shutdown flag received, closing bot...")
            await bot.close()
        
        # Run both tasks concurrently
        bot_task = asyncio.create_task(run_bot())
        shutdown_task = asyncio.create_task(monitor_shutdown())
        
        # Wait for either task to complete
        done, pending = await asyncio.wait(
            [bot_task, shutdown_task],
            return_when=asyncio.FIRST_COMPLETED
        )
        
        # Cancel pending tasks
        for task in pending:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        # Check if bot task had an exception
        if bot_task in done:
            try:
                await bot_task  # This will raise if there was an exception
            except Exception as e:
                logger.error(f"Bot task failed: {e}")
                raise
        
        logger.info("Discord bot shutdown completed successfully")
    except discord.errors.PrivilegedIntentsRequired as e:
        print(f"\n[ERROR] Privileged Intents Required!")
        print(f"\n📋 Щоб виправити:")
        print(f"   1. Відкрийте: https://discord.com/developers/applications")
        print(f"   2. Виберіть вашу аплікацію")
        print(f"   3. Перейдіть у розділ 'Bot' (ліва панель)")
        print(f"   4. Прокрутіть до 'Privileged Gateway Intents'")
        print(f"   5. Увімкніть:")
        print(f"      [OK] SERVER MEMBERS INTENT (обов'язково для on_member_join)")
        print(f"      [OK] MESSAGE CONTENT INTENT (якщо бот читає повідомлення)")
        print(f"   6. Збережіть зміни")
        print(f"   7. Перезапустіть бота")
        return
    except Exception as e:
        print(f"\n[ERROR] Failed to connect: {e}")
        raise
    finally:
        print("[SYNC] Discord bot cleanup started...")
        # Cleanup
        if redis_client:
            print("[SYNC] Closing Redis connection...")
            try:
                if hasattr(redis_client, 'aclose'):
                    await redis_client.aclose()
                elif hasattr(redis_client, 'close'):
                    await redis_client.close()
            except Exception as e:
                print(f"Warning: Redis cleanup error: {e}")
        
        print("[SYNC] Disposing database engine...")
        try:
            await engine.dispose()
        except Exception as e:
            print(f"Warning: Database cleanup error: {e}")
        
        print("[SYNC] Closing Discord bot...")
        try:
            if not bot.is_closed():
                await bot.close()
        except Exception as e:
            print(f"Warning: Discord bot close error: {e}")
            
        # Give extra time for cleanup
        await asyncio.sleep(2)
        print("[OK] Discord bot cleanup completed")


# ============= Graceful Shutdown Handler =============
shutdown_event = asyncio.Event()

def signal_handler(signum, frame):
    print(f"🛑 Discord bot received shutdown signal {signum}")
    shutdown_event.set()

# Register signal handlers for graceful shutdown
if os.name != 'nt':  # Unix systems
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
else:  # Windows
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGBREAK, signal_handler)


if __name__ == "__main__":
    print("[START] Starting Discord bot with graceful shutdown support...")
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("🛑 Discord bot shutdown via keyboard interrupt")
    except Exception as e:
        print(f"[ERROR] Discord bot error: {e}")
        sys.exit(1)
    finally:
        print("[OK] Discord bot shutdown complete")
