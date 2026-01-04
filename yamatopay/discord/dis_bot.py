import asyncio
import json
import os
from datetime import datetime, timedelta
from typing import Optional

from dotenv import load_dotenv
load_dotenv()
import discord
from discord.ext import commands
from sqlalchemy import BigInteger, Integer, String, create_engine, select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
import redis.asyncio as aioredis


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
GUILD_ID = int(os.getenv("DISCORD_CHANNEL_ID"))
REDIS_HOST = "localhost"
REDIS_PORT =  6379
REDIS_CHANNEL = "discord_invite"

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

# Redis client
redis_client: Optional[aioredis.Redis] = None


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


async def listen_redis():
    """Listen to Redis pub/sub for commands"""
    pubsub = redis_client.pubsub()
    await pubsub.subscribe(REDIS_CHANNEL)
    
    print("🔴 Redis listener started")
    
    async for message in pubsub.listen():
        if message["type"] == "message":
            try:
                data = json.loads(message["data"])
                print(f"_______________________")
                print(data)
                command = data.get("command")
                tg_id = data.get("tg_id")
                
                if command == "new":
                    # Create new invite
                    max_age = data.get("max_age", 0)  # 0 = never expires
                    await handle_new_invite(tg_id, max_age)
                    
                elif command == "delete":
                    # Delete user
                    await handle_delete_user(tg_id)
                    
            except Exception as e:
                print(f"[ERROR] Error processing Redis message: {e}")


async def handle_new_invite(tg_id: int, max_age: int):
    """Handle new invite creation request"""
    guild = bot.get_guild(GUILD_ID)
    if not guild:
        print(f"[ERROR] Guild {GUILD_ID} not found")
        return
    
    text_channel = guild.text_channels[0] if guild.text_channels else None
    if not text_channel:
        print("[ERROR] No text channels found")
        return
    
    try:
        # Create invite
        invite = await text_channel.create_invite(max_age=max_age, max_uses=0)
        
        # Save to database
        async with async_session_maker() as session:
            user = await create_user(session, tg_id, invite.code, invite.url)
            print(f"[OK] Created invite for tg_id={tg_id}: {invite.url}")
        
        # Send back to Redis
        await send_redis_message(tg_id, invite.url)
        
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


# ============= Discord Events =============
@bot.event
async def on_ready():
    """Bot is ready"""
    print(f"[OK] Logged in as {bot.user}")
    print(f"[STATS] Guilds: {len(bot.guilds)}")
    
    # Initialize database
    await init_db()
    
    # Start Redis listener
    bot.loop.create_task(listen_redis())


@bot.event
async def on_member_join(member: discord.Member):
    """Handle new member joining"""
    if member.guild.id != GUILD_ID:
        return
    
    print(f"[USER] New member joined: {member.name}")
    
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
                        print(f"🚫 Kicked {member.name} due to name mismatch")
                    except Exception as e:
                        print(f"[ERROR] Error kicking member: {e}")
                    return


# ============= Main =============
async def main():
    """Main entry point"""
    global redis_client
    
    # Connect to Redis
    redis_client = await aioredis.from_url(
        f"redis://{REDIS_HOST}:{REDIS_PORT}",
        decode_responses=True
    )
    print("[OK] Connected to Redis")
    
    try:
        # Start bot
        await bot.start(DISCORD_TOKEN)
    finally:
        # Cleanup
        await redis_client.close()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
