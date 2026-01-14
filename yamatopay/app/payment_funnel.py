"""
YAMATOPAY PAYMENT FUNNEL - Воронка для платіжного бота
Копія основної воронки, адаптована для YamatoPay
Оновлено: 2026-01-13
"""

# Імпортуємо всю логіку з основного бота
import sys
from pathlib import Path

# Додаємо шлях до основного бота
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Імпортуємо все з основного yamato_funnel
from app.yamato_funnel import (
    yamato_router,
    funnel_data,
    active_processes,
    init_funnel_user,
    save_funnel_progress,
    send_onboarding,
    restore_funnel_on_startup,
    YamatoStates,
    handle_telegram_error,
    MEMES_DIR
)

# Експортуємо все для використання в bot.py
__all__ = [
    'yamato_router',
    'funnel_data',
    'active_processes',
    'init_funnel_user',
    'save_funnel_progress',
    'send_onboarding',
    'restore_funnel_on_startup',
    'YamatoStates',
    'handle_telegram_error',
    'MEMES_DIR'
]

# Медіа для YamatoPay (використовуємо ті ж самі з основного бота)
# або можна створити окремі у yamatopay/memes/
