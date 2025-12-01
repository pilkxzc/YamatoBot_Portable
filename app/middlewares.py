from aiogram import BaseMiddleware
from aiogram.types import Message
from typing import Callable, Dict, Any, Awaitable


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
        # You can add menu-related logic here if needed
        return await handler(event, data)