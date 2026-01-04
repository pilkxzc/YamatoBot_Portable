import logging
import asyncio
import os
import os.path
import tempfile
import socket
import threading
from threading import Lock
import weakref

try:
    import redis.asyncio as redis
except Exception:
    # allow running without redis package installed (we'll fallback to fakeredis)
    redis = None

try:
    from fakeredis import FakeRedis
except ImportError:
    FakeRedis = None

logger = logging.getLogger(__name__)

# Global shared state for fakeredis instances
_shared_state = {
    'instance': None,
    'lock': Lock(),
    'subscribers': weakref.WeakSet()
}


# Глобальна змінна для зберігання єдиного екземпляру FakeRedis
_fake_redis_instance = None

async def create_redis_client():
    """Create and return an async Redis client.

    Tries to connect to a real Redis server (using REDIS_URL or REDIS_HOST/PORT).
    If that fails, falls back to a file-based fakeredis instance (developer mode)
    that persists data between processes to allow bot communication.
    For fakeredis, uses a single shared instance across all calls to maintain pub/sub state.
    """
    global _fake_redis_instance
    
    REDIS_URL = os.getenv("REDIS_URL")
    REDIS_HOST = os.getenv("REDIS_HOST", "redis")
    REDIS_PORT = os.getenv("REDIS_PORT", "6379")

    url = REDIS_URL or f"redis://{REDIS_HOST}:{REDIS_PORT}"

    # First try real redis
    try:
        client = await redis.from_url(url, decode_responses=True)
        try:
            # quick health check
            await client.ping()
            logger.info(f"[OK] Connected to Redis at {url}")
            return client
        except Exception as e:
            logger.warning(f"Cannot ping Redis at {url}: {e}")
            # try to close underlying client if possible
            try:
                await client.close()
            except Exception:
                pass
            raise
    except Exception:
        # Fallback to file-based fakeredis for local development (no Docker)
        if FakeRedis is None:
            raise RuntimeError(
                "Redis connection failed and fakeredis is not installed. "
                "Install it with: pip install fakeredis"
            )

        # Create or get shared fakeredis instance
        with _shared_state['lock']:
            if _shared_state['instance'] is None:
                try:
                    # Create new instance with in-memory storage
                    _shared_state['instance'] = FakeRedis(
                        decode_responses=True,
                        connected=True
                    )
                    logger.warning("[WARNING]  Using in-memory fakeredis for local development")
                    
                    # Test the instance
                    _shared_state['instance'].ping()
                    logger.info("[OK] FakeRedis instance created and tested successfully")
                except Exception as e:
                    logger.error(f"[ERROR] Error initializing FakeRedis: {e}")
                    raise
            else:
                logger.info("[OK] Using existing fakeredis instance")
            
            sync_client = _shared_state['instance']
            _shared_state['subscribers'].add(sync_client)
            logger.info(f"[STATS] Active subscribers: {len(_shared_state['subscribers'])}")

        # Wrap sync fakeredis client to provide async-compatible API used in the project
        class AsyncPubSub:
            def __init__(self, sync_pubsub):
                self._ps = sync_pubsub
                self._subscribed_channels = set()
                logger.info("📢 Created new AsyncPubSub wrapper")

            async def subscribe(self, *channels):
                loop = asyncio.get_running_loop()
                try:
                    logger.info(f"[SYNC] Subscribing to channels: {channels}")
                    result = await loop.run_in_executor(None, lambda: self._ps.subscribe(*channels))
                    self._subscribed_channels.update(channels)
                    logger.info(f"[OK] Successfully subscribed to {channels}")
                    return result
                except Exception as e:
                    logger.error(f"[ERROR] Error subscribing to {channels}: {e}")
                    raise

            async def unsubscribe(self, *channels):
                loop = asyncio.get_running_loop()
                try:
                    await loop.run_in_executor(None, lambda: self._ps.unsubscribe(*channels))
                    self._subscribed_channels.difference_update(channels)
                    logger.info(f"[OK] Unsubscribed from {channels}")
                except Exception as e:
                    logger.error(f"[ERROR] Error unsubscribing from {channels}: {e}")
                    raise

            async def close(self):
                loop = asyncio.get_running_loop()
                try:
                    await loop.run_in_executor(None, lambda: self._ps.close())
                    self._subscribed_channels.clear()
                    logger.info("[OK] PubSub connection closed")
                except Exception as e:
                    logger.error(f"[ERROR] Error closing PubSub: {e}")
                    raise

            async def listen(self):
                loop = asyncio.get_running_loop()
                logger.info(f"🎧 Starting to listen on channels: {self._subscribed_channels}")
                
                while True:
                    try:
                        msg = await loop.run_in_executor(None, lambda: self._ps.get_message(timeout=1))
                        if not msg:
                            await asyncio.sleep(0.1)
                            continue
                        
                        # Enhanced logging for messages
                        msg_type = msg.get('type', 'unknown')
                        if msg_type != 'subscribe':
                            logger.info(f"📨 Redis message received:")
                            logger.info(f"   Type: {msg_type}")
                            logger.info(f"   Channel: {msg.get('channel', 'N/A')}")
                            logger.info(f"   Data: {msg.get('data', 'N/A')}")
                        
                        yield msg
                    except Exception as e:
                        logger.error(f"[ERROR] Error in PubSub listen: {e}")
                        await asyncio.sleep(1)  # Avoid tight loop on error

        class AsyncFakeRedis:
            def __init__(self, sync_client):
                self._client = sync_client

            def pubsub(self):
                sync_ps = self._client.pubsub()
                return AsyncPubSub(sync_ps)

            async def publish(self, channel, message):
                loop = asyncio.get_running_loop()
                try:
                    logger.info(f"📤 Publishing to channel '{channel}'")
                    logger.info(f"   Message: {message}")
                    
                    with _shared_state['lock']:
                        # Count active subscribers
                        active_subs = len([s for s in _shared_state['subscribers'] if hasattr(s, '_pubsub_channels') and channel in s._pubsub_channels])
                        logger.info(f"   Active subscribers for channel: {active_subs}")
                        
                        result = await loop.run_in_executor(None, lambda: self._client.publish(channel, message))
                        
                    logger.info(f"[OK] Published to channel '{channel}', receivers: {result}")
                    if result == 0:
                        logger.warning(f"[WARNING]  No subscribers received message on channel '{channel}'")
                        logger.warning(f"   This might be because subscribers haven't completed subscription yet")
                    return result
                except Exception as e:
                    logger.error(f"[ERROR] Error publishing to '{channel}': {e}")
                    logger.error(f"   Exception details: {str(e)}")
                    raise

            async def ping(self):
                loop = asyncio.get_running_loop()
                return await loop.run_in_executor(None, lambda: self._client.ping())

            async def close(self):
                # fakeredis has close on client
                loop = asyncio.get_running_loop()
                try:
                    return await loop.run_in_executor(None, lambda: self._client.close())
                except Exception:
                    return None

            async def aclose(self):
                return await self.close()

            # provide attribute access fallback
            def __getattr__(self, name):
                return getattr(self._client, name)

        import asyncio as _asyncio
        client = AsyncFakeRedis(sync_client)
        return client
