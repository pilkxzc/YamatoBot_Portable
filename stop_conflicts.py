"""
🛑 Bot Conflict Resolver
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Утиліта для закриття конфліктуючих інстансів ботів
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import os
import sys
from datetime import datetime
from dotenv import load_dotenv
from aiogram import Bot

load_dotenv()

async def stop_all_bot_instances():
    """Stop all bot polling instances by dropping pending updates"""
    tokens = [
        os.getenv("ttoken"),
        os.getenv("ttoken_payment"), 
    ]
    
    tokens = [t for t in tokens if t]  # Remove None values
    
    print(f"[RESOLVER] Found {len(tokens)} bot tokens to check")
    print(f"[TIME] {datetime.now().strftime('%H:%M:%S')}")
    print()
    
    for i, token in enumerate(tokens, 1):
        if not token:
            continue
            
        try:
            print(f"[BOT {i}] Checking bot with token {token[:10]}...")
            bot = Bot(token=token)
            
            # Get bot info
            me = await bot.get_me()
            print(f"[BOT {i}] Found @{me.username} (ID: {me.id})")
            
            # Drop pending updates to stop any active polling
            await bot.delete_webhook(drop_pending_updates=True)
            print(f"[BOT {i}] Dropped pending updates for @{me.username}")
            
            # Close the session
            await bot.session.close()
            print(f"[BOT {i}] Closed session for @{me.username}")
            
        except Exception as e:
            print(f"[BOT {i}] Error: {e}")
    
    print()
    print("[RESOLVER] All bot instances checked")
    print("[RESOLVER] You can now start the bots safely")

async def main():
    print("🛑 Bot Conflict Resolver")
    print("=" * 40)
    
    try:
        await stop_all_bot_instances()
    except Exception as e:
        print(f"[ERROR] {e}")
    
    print("=" * 40)
    print("[OK] Resolver finished")

if __name__ == "__main__":
    asyncio.run(main())