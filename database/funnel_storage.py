"""
Persistent storage для воронки Yamato
Зберігає прогрес та заплановані повідомлення в БД
"""

import json
import logging
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy import select, update, delete
from database.models import async_session, FunnelProgress, ScheduledBlock
from database.supabase_client import supabase_client

logger = logging.getLogger(__name__)


class FunnelStorage:
    """Клас для роботи з persistent storage воронки"""
    
    @staticmethod
    async def save_user_progress(tg_id: int, stage: str, data: Dict[str, Any]):
        """Зберегти або оновити прогрес користувача"""
        try:
            async with async_session() as session:
                # Перевіряємо, чи існує запис
                result = await session.execute(
                    select(FunnelProgress).where(FunnelProgress.tg_id == tg_id)
                )
                existing = result.scalar_one_or_none()
                
                data_json = json.dumps(data, ensure_ascii=False)
                
                if existing:
                    # Оновлюємо
                    await session.execute(
                        update(FunnelProgress)
                        .where(FunnelProgress.tg_id == tg_id)
                        .values(
                            stage=stage,
                            data=data_json,
                            last_updated=datetime.now()
                        )
                    )
                else:
                    # Створюємо новий
                    new_progress = FunnelProgress(
                        tg_id=tg_id,
                        stage=stage,
                        data=data_json,
                        last_updated=datetime.now()
                    )
                    session.add(new_progress)
                
                await session.commit()
                logger.debug(f"[OK] Збережено прогрес для {tg_id}: stage={stage}")
                
                # 🔄 АВТОМАТИЧНА СИНХРОНІЗАЦІЯ В SUPABASE
                try:
                    await supabase_client.save_funnel_progress(tg_id, stage, data)
                    logger.debug(f"✅ Прогрес {tg_id} синхронізовано в Supabase")
                except Exception as sync_error:
                    logger.warning(f"⚠️ Не вдалося синхронізувати прогрес в Supabase: {sync_error}")
                    
        except Exception as e:
            logger.error(f"[ERROR] Помилка збереження прогресу {tg_id}: {e}")
    
    @staticmethod
    async def load_user_progress(tg_id: int) -> Optional[Dict[str, Any]]:
        """Завантажити прогрес користувача з БД"""
        try:
            async with async_session() as session:
                result = await session.execute(
                    select(FunnelProgress).where(FunnelProgress.tg_id == tg_id)
                )
                progress = result.scalar_one_or_none()
                
                if progress:
                    data = json.loads(progress.data)
                    data["stage"] = progress.stage
                    logger.debug(f"[OK] Завантажено прогрес для {tg_id}: stage={progress.stage}")
                    return data
                return None
        except Exception as e:
            logger.error(f"[ERROR] Помилка завантаження прогресу {tg_id}: {e}")
            return None
    
    @staticmethod
    async def load_all_progress() -> Dict[int, Dict[str, Any]]:
        """Завантажити весь прогрес (для ініціалізації при старті)"""
        try:
            result = {}
            async with async_session() as session:
                rows = await session.execute(select(FunnelProgress))
                for row in rows.scalars():
                    data = json.loads(row.data)
                    data["stage"] = row.stage
                    result[row.tg_id] = data
            logger.info(f"[OK] Завантажено прогрес {len(result)} користувачів")
            return result
        except Exception as e:
            logger.error(f"[ERROR] Помилка завантаження всього прогресу: {e}")
            return {}
    
    @staticmethod
    async def schedule_block(tg_id: int, block_key: str, scheduled_time: datetime):
        """Зберегти заплановану відправку блоку"""
        try:
            async with async_session() as session:
                # Видаляємо старі записи для цього блоку (якщо є)
                await session.execute(
                    delete(ScheduledBlock).where(
                        ScheduledBlock.tg_id == tg_id,
                        ScheduledBlock.block_key == block_key,
                        ScheduledBlock.sent == 0
                    )
                )
                
                # Додаємо новий
                scheduled = ScheduledBlock(
                    tg_id=tg_id,
                    block_key=block_key,
                    scheduled_time=scheduled_time,
                    created_at=datetime.now(),
                    sent=0
                )
                session.add(scheduled)
                await session.commit()
                logger.debug(f"[OK] Заплановано {block_key} для {tg_id} на {scheduled_time}")
        except Exception as e:
            logger.error(f"[ERROR] Помилка планування блоку {block_key} для {tg_id}: {e}")
    
    @staticmethod
    async def cancel_block(tg_id: int, block_key: str):
        """Скасувати заплановану відправку"""
        try:
            async with async_session() as session:
                await session.execute(
                    update(ScheduledBlock)
                    .where(
                        ScheduledBlock.tg_id == tg_id,
                        ScheduledBlock.block_key == block_key,
                        ScheduledBlock.sent == 0
                    )
                    .values(sent=2)  # 2 = cancelled
                )
                await session.commit()
                logger.debug(f"[OK] Скасовано {block_key} для {tg_id}")
        except Exception as e:
            logger.error(f"[ERROR] Помилка скасування {block_key} для {tg_id}: {e}")
    
    @staticmethod
    async def cancel_all_blocks(tg_id: int):
        """Скасувати всі заплановані блоки для користувача"""
        try:
            async with async_session() as session:
                await session.execute(
                    update(ScheduledBlock)
                    .where(ScheduledBlock.tg_id == tg_id, ScheduledBlock.sent == 0)
                    .values(sent=2)
                )
                await session.commit()
                logger.debug(f"[OK] Скасовано всі блоки для {tg_id}")
        except Exception as e:
            logger.error(f"[ERROR] Помилка скасування всіх блоків для {tg_id}: {e}")
    
    @staticmethod
    async def reset_user_progress(tg_id: int):
        """Повністю видалити прогрес користувача з БД (для перезапуску воронки)"""
        try:
            async with async_session() as session:
                # Видаляємо прогрес
                await session.execute(
                    delete(FunnelProgress).where(FunnelProgress.tg_id == tg_id)
                )
                # Видаляємо всі заплановані блоки
                await session.execute(
                    delete(ScheduledBlock).where(ScheduledBlock.tg_id == tg_id)
                )
                await session.commit()
                logger.info(f"[SYNC] Повністю очищено прогрес для {tg_id} з БД")
        except Exception as e:
            logger.error(f"[ERROR] Помилка очищення прогресу {tg_id}: {e}")
    
    @staticmethod
    async def mark_block_sent(tg_id: int, block_key: str):
        """Позначити блок як відправлений"""
        try:
            async with async_session() as session:
                await session.execute(
                    update(ScheduledBlock)
                    .where(
                        ScheduledBlock.tg_id == tg_id,
                        ScheduledBlock.block_key == block_key
                    )
                    .values(sent=1)
                )
                await session.commit()
        except Exception as e:
            logger.error(f"[ERROR] Помилка позначення відправки {block_key} для {tg_id}: {e}")
    
    @staticmethod
    async def get_pending_blocks(before_time: datetime = None):
        """Отримати всі невідправлені блоки, час яких уже настав"""
        try:
            if before_time is None:
                before_time = datetime.now()
            
            async with async_session() as session:
                result = await session.execute(
                    select(ScheduledBlock).where(
                        ScheduledBlock.sent == 0,
                        ScheduledBlock.scheduled_time <= before_time
                    )
                )
                blocks = result.scalars().all()
                return [(b.tg_id, b.block_key, b.scheduled_time) for b in blocks]
        except Exception as e:
            logger.error(f"[ERROR] Помилка отримання pending блоків: {e}")
            return []
