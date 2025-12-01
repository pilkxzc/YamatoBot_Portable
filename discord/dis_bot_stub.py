"""
📡 Simple Discord Bot Stub
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Заглушка для Discord бота поки не виправимо PyNaCl
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import asyncio
import logging
from pathlib import Path
import sys

# Setup paths
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from console_fix import setup_stable_console
    setup_stable_console()
except:
    pass

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Shutdown flag
shutdown_flag = asyncio.Event()

def safe_print(text):
    """Safe printing with encoding fallback"""
    try:
        print(text)
    except UnicodeEncodeError:
        safe_text = text.encode('ascii', errors='replace').decode('ascii')
        print(safe_text)

async def main():
    """Discord bot main function - stub version"""
    safe_print("[DISCORD] Discord bot stub started")
    safe_print("[DISCORD] Note: Full Discord.py features disabled due to PyNaCl dependency")
    safe_print("[DISCORD] Bot will run in stub mode until dependencies are fixed")
    
    try:
        # Simple keepalive loop
        while not shutdown_flag.is_set():
            safe_print(f"[DISCORD] Stub keepalive: {asyncio.get_event_loop().time():.1f}")
            await asyncio.sleep(30)
            
    except asyncio.CancelledError:
        safe_print("[DISCORD] Stub bot cancelled")
    except Exception as e:
        safe_print(f"[DISCORD] Stub bot error: {e}")
    finally:
        safe_print("[DISCORD] Discord bot stub stopped")

if __name__ == "__main__":
    asyncio.run(main())