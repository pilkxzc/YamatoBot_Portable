import asyncio
import json
import os

# Ensure repo root imports
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.redis_client import create_redis_client

CHANNEL = "payment_notifications"

async def main():
    client = await create_redis_client()
    test = {
        "tg_id": int(os.getenv("TEST_TG_ID", "7595525097")),
        "status": os.getenv("TEST_STATUS", "completed"),
        "amount": float(os.getenv("TEST_AMOUNT", "50"))
    }
    print("Publishing test payment:", test)
    
    # Wait a moment for subscribers to be ready
    await asyncio.sleep(1)
    
    result = await client.publish(CHANNEL, json.dumps(test))
    print(f"Published to {result} subscribers")
    
    if result == 0:
        print("[ERROR] No active subscribers found.")
        print("[INFO] Make sure both bots are running and subscribed to 'payment_notifications'")
    else:
        print("[OK] Message sent successfully!")
    
    try:
        await client.close()
    except Exception:
        pass

if __name__ == "__main__":
    asyncio.run(main())
