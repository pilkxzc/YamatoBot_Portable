from aiogram import BaseMiddleware
from aiogram.types import Message
from typing import Callable, Dict, Any, Awaitable
import logging

logger = logging.getLogger(__name__)

class MenuMiddleware(BaseMiddleware):
    """
    Middleware for handling menu functionality
    """
    
    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: Dict[str, Any]
    ) -> Any:
        logger.info(f"[MIDDLEWARE] Processing message from {event.from_user.id}: {event.text}")
        
        try:
            result = await handler(event, data)
            logger.info(f"[MIDDLEWARE] Handler completed for {event.from_user.id}")
            return result
        except Exception as e:
            logger.error(f"[MIDDLEWARE] Error in handler: {e}", exc_info=True)
            raise
