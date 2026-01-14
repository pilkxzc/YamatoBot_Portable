from database.models import async_session
from database.models import User, UserOrder, Influencer, UserPayed, InfluencersID
from sqlalchemy import select, delete, func, update
#import datetime
from datetime import time, datetime, timedelta
from typing import Optional, Dict, Any
import time
import logging
import pandas as pd
from io import BytesIO
from sqlalchemy.orm import selectinload
from sqlalchemy import join
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def set_user(tg_id: int,  user_name: str = None, price_plan: float = 0.0) -> None:
    async with async_session() as session:
        user = await session.scalar(select(User).where(User.tg_id==tg_id))

        if not user:
            #now_timestamp = int(time.time())
            #date_exp_timestamp = int((datetime.now() + timedelta(days=30)).timestamp())
            new_user = User(
                tg_id= tg_id,
                user_name=user_name or "",
                date_reg=datetime.now()
            )

            session.add(new_user)
            await session.commit()


async def get_users():
    async with async_session() as session:
        result = await session.execute(select(User))
        return result.scalars().all()
        #return await session.scalars(select(User))

async def get_users_count() -> int:
    """Count all unique users from User, UserOrder, and UserPayed tables."""
    try:
        async with async_session() as session:
            # Get unique tg_ids from all tables
            users_ids = await session.execute(select(User.tg_id))
            orders_ids = await session.execute(select(UserOrder.tg_id))
            payed_ids = await session.execute(select(UserPayed.tg_id))
            
            all_ids = set()
            all_ids.update(row[0] for row in users_ids.fetchall())
            all_ids.update(row[0] for row in orders_ids.fetchall())
            all_ids.update(row[0] for row in payed_ids.fetchall())
            
            return len(all_ids)
    except Exception as e:
        logger.error(f"get_users_count - {e}")
        return 0

async def get_users_page(page: int = 1, page_size: int = 10):
    """Return list of all users (from User, UserOrder, UserPayed) for the given page."""
    try:
        if page < 1:
            page = 1
        
        async with async_session() as session:
            # Collect all unique users from all tables
            users_dict = {}
            
            # From User table
            user_rows = await session.execute(
                select(User.tg_id, User.user_name, User.date_reg)
            )
            for tg_id, user_name, date_reg in user_rows.fetchall():
                users_dict[tg_id] = {
                    "tg_id": tg_id,
                    "name": user_name,
                    "date_reg": date_reg,
                    "email": None
                }
            
            # From UserOrder table (might have users not in User yet)
            order_rows = await session.execute(
                select(UserOrder.tg_id, UserOrder.email, UserOrder.date_reg)
            )
            for tg_id, email, date_reg in order_rows.fetchall():
                if tg_id not in users_dict:
                    users_dict[tg_id] = {
                        "tg_id": tg_id,
                        "name": None,
                        "date_reg": date_reg,
                        "email": email
                    }
                else:
                    users_dict[tg_id]["email"] = email
            
            # From UserPayed table
            payed_rows = await session.execute(
                select(UserPayed.tg_id, UserPayed.date_start)
            )
            for tg_id, date_start in payed_rows.fetchall():
                if tg_id not in users_dict:
                    users_dict[tg_id] = {
                        "tg_id": tg_id,
                        "name": None,
                        "date_reg": date_start,
                        "email": None
                    }
            
            # Sort by date_reg descending
            all_users = sorted(
                users_dict.values(),
                key=lambda x: x["date_reg"] if x["date_reg"] else datetime.min,
                reverse=True
            )
            
            # Paginate
            offset = (page - 1) * page_size
            return all_users[offset:offset + page_size]
            
    except Exception as e:
        logger.error(f"get_users_page - {e}")
        return []

async def add_user_if_notexists(tg_id:int, name:str, price_plan:float, day_plan:int):
    try:
        async with async_session() as session:
            user = await session.scalar(select(UserOrder).where(UserOrder.tg_id == tg_id))
            expiration = datetime.now() + timedelta(days=day_plan)
            if not user:
                now = datetime.now()
                new_user = UserOrder(
                    tg_id=tg_id,
                    date_reg=now,
                    date_exp=expiration,
                    price_plan=price_plan,
                    day_plan=day_plan,
                    name=name,
                    email=""
                )
                session.add(new_user)
                await session.commit()
            else:
                user.date_reg = datetime.now()
                user.date_exp = expiration
                user.price_plan = price_plan
                user.day_plan = day_plan
                user.name=name
                await session.commit()
    except Exception as e:
        logger.error(f"add_user_if_notexists - {e}")

async def add_mail(tg_id:int, mail:str):
    try:
        async with async_session() as session:
            user = await session.scalar(select(UserOrder).where(UserOrder.tg_id == tg_id))
            if not user:
                return None
            else:
                user.email = mail
                await session.commit()
    except Exception as e:
        logger.error(f"add_mail db - {e}")

async def add_promo(tg_id:int, promo:str):
    try:
        async with async_session() as session:
            user = await session.scalar(select(Influencer).where(Influencer.tg_id == tg_id))
            if not user:
                new_user = Influencer(
                    tg_id=tg_id,
                    promo=promo
                )
                session.add(new_user)
                await session.commit()
            else:
                user.promo = promo
                await session.commit()
    except Exception as e:
        logger.error(f"add_promo db - {e}")

async def go_pay(tg_id:int):
    async with async_session() as session:
        user = await session.scalar(select(UserOrder).where(UserOrder.tg_id==tg_id))
        print(user)
        if user:
            return user.price_plan
        else:
            return None


async def add_userpayes(tg_id:int, price_plan:float, day_plan:int, tg_link:str, disc_link:str):
    async with async_session() as session:
        try:
            # 1. Спочатку перевіряємо/створюємо запис у таблиці User
            user_record = await session.scalar(select(User).where(User.tg_id == tg_id))
            if not user_record:
                # Створюємо користувача якщо його немає
                new_user_record = User(
                    tg_id=tg_id,
                    user_name="Unknown",  # Буде оновлено при /start
                    date_reg=datetime.now()
                )
                session.add(new_user_record)
                await session.flush()  # Зберігаємо перед створенням підписки
                logging.info(f"✅ Створено запис користувача в таблиці User для {tg_id}")
            
            # 2. Тепер працюємо з таблицею UserPayed
            user = await session.scalar(select(UserPayed).where(UserPayed.tg_id == tg_id))
            now1 = datetime.now()
            expiration = now1 + timedelta(days=day_plan)
            notification_day = [1,3,7]
            notif_x = []
            for x in notification_day:
                notif_x.append(expiration - timedelta(days=x))
            
            if not user:
                new_user = UserPayed(
                    tg_id=tg_id,
                    date_start=now1,
                    date_exp=expiration,
                    price_plan=price_plan,
                    tg_link=tg_link,
                    disc_link=disc_link,
                    date_notif1=notif_x[0],
                    date_notif2=notif_x[1],
                    date_notif3=notif_x[2]
                )
                session.add(new_user)
                logging.info(f"✅ Створено підписку для {tg_id} на {day_plan} днів")
            else:
                user.date_start=now1
                user.date_exp = expiration
                user.price_plan = price_plan
                user.tg_link=tg_link
                user.disc_link=disc_link
                user.date_notif1=notif_x[0]
                user.date_notif2=notif_x[1]
                user.date_notif3=notif_x[2]
                logging.info(f"✅ Оновлено підписку для {tg_id} на {day_plan} днів")
            
            await session.commit()
            
            # 🔄 АВТОМАТИЧНА СИНХРОНІЗАЦІЯ В SUPABASE (без await - запустити в фоні)
            try:
                import asyncio
                from database.supabase_client import supabase_client
                
                async def sync_to_supabase():
                    """Фонова синхронізація в Supabase"""
                    try:
                        # Синхронізуємо користувача
                        user_data = {
                            'tg_id': tg_id,
                            'user_name': user_record.user_name if user_record else 'Unknown',
                            'name': user_record.user_name if user_record else 'Unknown',
                            'date_reg': user_record.date_reg.isoformat() if user_record and user_record.date_reg else datetime.now().isoformat(),
                            'created_at': user_record.date_reg.isoformat() if user_record and user_record.date_reg else datetime.now().isoformat(),
                            'updated_at': datetime.now().isoformat()
                        }
                        await supabase_client.upsert_user(user_data)
                        
                        # Синхронізуємо підписку
                        sub_data = {
                            'user_id': tg_id,
                            'plan_type': 'standard',
                            'start_date': now1.isoformat(),
                            'end_date': expiration.isoformat(),
                            'price_plan': float(price_plan),
                            'tg_link': tg_link,
                            'disc_link': disc_link,
                            'date_notif1': notif_x[0].isoformat(),
                            'date_notif2': notif_x[1].isoformat(),
                            'date_notif3': notif_x[2].isoformat(),
                            'is_active': True,
                            'updated_at': datetime.now().isoformat()
                        }
                        await supabase_client.upsert_subscription(sub_data)
                        logging.info(f"✅ Підписку {tg_id} синхронізовано в Supabase")
                    except Exception as e:
                        logging.warning(f"⚠️ Фонова синхронізація Supabase: {e}")
                
                # Запускаємо синхронізацію в фоні
                asyncio.create_task(sync_to_supabase())
                
            except Exception as sync_error:
                logging.debug(f"Синхронізація Supabase пропущена: {sync_error}")
            
            return True
        except Exception as e:
            logging.error(f"user to pay -  but {e}")
            return False
    

async def set_invite_discord(tg_id: int, disd_url:str):
    async with async_session() as session:
        try:
            user = await session.scalar(select(UserPayed).where(UserPayed.tg_id == tg_id))
            if user:
                user.disc_link = disd_url
                await session.commit()
                return True
            return False
        except Exception as e:
            logging.error(f"set_invite_discord {e}")
            return False


async def menu_subscribe(tg_id:int):
    async with async_session() as session:
        try:
            user = await session.scalar(select(UserPayed).where(UserPayed.tg_id == tg_id))
            if user == None:
                return {
                        "type":False,
                        "text":"Ви ще не були нашим користувачем, оберіть тариф та оплатіть"
                        }
            else:
                now = datetime.now()
                if now>user.date_exp:
                    return {
                        "type":False,
                        "text":"Закінчився термін дії"
                        }
                else:
                    return {
                            "type": True,
                            "text":[user.tg_link, user.disc_link]
                        }
        except Exception as e:
            logging.error(f"databese menu_subscribe - {e}")
            return None

async def user_get_exptime(tg_id:int):
    async with async_session() as session:
        try:
            user = await session.scalar(select(UserPayed).where(UserPayed.tg_id == tg_id))
        except Exception as e:
            logging.error(f" user_get_exptime = {e}")
            return None
        if user == None:
            return None
        if user:
            return user.date_exp
            #d = user.date_exp - datetime.now()
            #return d

async def get_id_run_out():
    current_time = datetime.now()
    async with async_session() as session:
        result = await session.execute(
            select(UserPayed.tg_id).where(UserPayed.date_exp <= current_time)
        )
        tg_ids = result.scalars().all()
        return tg_ids


async def delete_users_by_ids(tg_ids: list[int]):
    async with async_session() as session:
        try:
            await session.execute(
                delete(UserPayed).where(UserPayed.tg_id.in_(tg_ids))
            )
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.error(f"Ошибка при удалении tg_ids: {e}")

async def delete_user_by_id(tg_id: int):
    async with async_session() as session:
        try:
            await session.execute(
                delete(UserPayed).where(UserPayed.tg_id == tg_id)
            )
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.error(f"Ошибка при удалении tg_id={tg_id}: {e}")


async def delete_user_completely(tg_id: int) -> bool:
    """Повне видалення користувача з усіх таблиць"""
    from database.models import FunnelProgress, ScheduledBlock
    async with async_session() as session:
        try:
            # Видаляємо з UserPayed
            await session.execute(
                delete(UserPayed).where(UserPayed.tg_id == tg_id)
            )
            # Видаляємо з UserOrder
            await session.execute(
                delete(UserOrder).where(UserOrder.tg_id == tg_id)
            )
            # Видаляємо з FunnelProgress
            await session.execute(
                delete(FunnelProgress).where(FunnelProgress.tg_id == tg_id)
            )
            # Видаляємо заплановані блоки
            await session.execute(
                delete(ScheduledBlock).where(ScheduledBlock.tg_id == tg_id)
            )
            # Видаляємо з User (основна таблиця)
            await session.execute(
                delete(User).where(User.tg_id == tg_id)
            )
            
            await session.commit()
            logger.info(f"✅ Користувач {tg_id} повністю видалено з БД")
            return True
        except Exception as e:
            await session.rollback()
            logger.error(f"❌ Помилка при повному видаленні користувача {tg_id}: {e}")
            return False




async def get_users_ids_notification():
    current_date = datetime.now()
    async with async_session() as session:
        try:
            result = await session.execute(
                select(UserPayed.tg_id).where(
                    (UserPayed.date_notif1 < current_date) |
                    (UserPayed.date_notif2 < current_date) |
                    (UserPayed.date_notif3 < current_date)
                )
            )
            users_to_notify = result.scalars().all()
            return users_to_notify
        except Exception as e:
            logger.error(f"get_usersid_notification - {e}")
            return []


async def get_email_name_to_id(tg_id: int):
    async with async_session() as session:
        try:
            result = await session.execute(
                select(UserOrder.name, UserOrder.email).where(
                    (UserOrder.tg_id==tg_id)
                )
            )
            #users_to_notify = result.scalars().all()
            users_to_notify = result.first()
            return users_to_notify
        except Exception as e:
            logger.error(f"get_email_name_to id - {e}")
            return []

async def get_users_without_discord():
    """Повертає список користувачів, які оплатили але не мають Discord посилання"""
    async with async_session() as session:
        try:
            # Вибираємо користувачів у яких є запис в UserPayed але disc_link пустий або null
            result = await session.execute(
                select(UserPayed.tg_id, UserPayed.date_exp)
                .where(
                    (UserPayed.disc_link == "") | 
                    (UserPayed.disc_link == None)
                )
            )
            rows = result.fetchall()
            
            users = []
            for row in rows:
                tg_id = row[0]
                date_exp = row[1]
                
                # Перевіряємо чи підписка ще активна
                if date_exp > datetime.now():
                    # Рахуємо скільки днів залишилось
                    days_left = (date_exp - datetime.now()).days
                    users.append({
                        "tg_id": tg_id,
                        "day_plan": days_left
                    })
            
            logger.info(f"Знайдено {len(users)} користувачів без Discord посилання")
            return users
            
        except Exception as e:
            logger.error(f"get_users_without_discord - {e}")
            return []

async def get_set_id_notification(tg_id: int):
    current_date = datetime.now()
    async with async_session() as session:
        try:
            user = await session.scalar(select(UserPayed).where(UserPayed.tg_id == tg_id))
            if user:
                date_end = user.date_exp
                if  user.date_notif1 and current_date>user.date_notif1:
                    user.date_notif1 = date_end
                if user.date_notif2 and current_date>user.date_notif2:
                    user.date_notif2 = date_end
                if user.date_notif3 and current_date>user.date_notif3:
                    user.date_notif3 = date_end
                await session.commit()
                return (current_date, date_end)
            else:
                logging.info(f"Пользователь с tg_id={tg_id} не найден. Notification rq")
                return None
        except Exception as e:
            logging.error(f"get_set_id_notification( = {e}")
            return None

async def get_userspayed_count():
    try:
        async with async_session() as session:
            result = await session.execute(
                select(func.count(UserPayed.id))
            )
            count = result.scalar_one()
        return count
    except Exception as e:
            logging.error(f"get_userspayed_count = {e}")
            return None

async def get_userspayed_countweek():
    try:
        current_date = datetime.now()
        cutoff_date = current_date - timedelta(days=7)
        async with async_session() as session:
            result = await session.execute(
                select(func.count()).select_from(UserPayed).where(UserPayed.date_start >= cutoff_date)
            )
            count = result.scalar()
        return count
    except Exception as e:
            logging.error(f"get_userspayed_countweek = {e}")
            return None

async def get_userspayed_today():
    try:
        now = datetime.now()
        time0 = now.replace(hour=0, minute=0, second=0, microsecond=0)
        #start_of_day = datetime.combine(now.date(), time0)
        async with async_session() as session:
            result = await session.execute(
                select(func.count()).select_from(UserPayed).where(UserPayed.date_start >= time0)
            )
            count = result.scalar()
        return count
    except Exception as e:
            logging.error(f"get_userspayed_today = {e}")
            return None

async def get_item_from_id(tg_id:int):
    try:
        async with async_session() as session:
            user = await session.scalar(select(UserPayed).where(UserPayed.tg_id==tg_id))
            userInfluencer = await session.scalar(select(Influencer).where(Influencer.tg_id==tg_id))
            if user and userInfluencer:
                return {
                        "date_start": user.date_start,
                        "date_end": user.date_exp,
                        "pricePlan": user.price_plan,
                        "promo": userInfluencer.promo
                        }
            else:
                return None
    except Exception as e:
            logging.error(f"get_item_from_id = {e}")
            return None

async def get_id_from_username(name:str):
    try:
        async with async_session() as session:
            user = await session.scalar(select(UserOrder).where(UserOrder.name==name))
            if user:
                return user.tg_id
            else:
                return None
    except Exception as e:
            logging.error(f"get_item_from_id = {e}")
            return None



async def getxls_payed():
    try:
        async with async_session() as session:
            result = await session.execute(
            select(
                UserPayed.tg_id,
                UserPayed.date_start,
                UserPayed.date_exp,
                UserPayed.price_plan,
                UserOrder.name,
                UserOrder.email,
                Influencer.promo
            ).join(UserOrder, UserPayed.tg_id == UserOrder.tg_id)
            .join(Influencer, UserPayed.tg_id == Influencer.tg_id)
            )
            rows = result.all()
    except Exception as e:
        logger.error(f"get xls admin 1 step, read db - {e}")
        return None

    try:
        df = pd.DataFrame(rows, columns=[
            'tg_id',
            'date_start',
            'date_exp',
            'price_plan',
            'name',
            'email',
            'promo'
        ])

        with BytesIO() as buffer:
            df.to_excel(buffer, index=False)
            buffer.seek(0)
            return buffer.getvalue()
    except Exception as e:
        logger.error(f"get xls admin 2 step compress - {e}")
        return None


async def get_promo_counts():
    try:
        async with async_session() as session:
            result = await session.execute(
                select(
                    Influencer.promo,
                    func.count(Influencer.tg_id).label('cnt')
                ).group_by(Influencer.promo)
            )
            return result.all()
    except Exception as e:
        logger.error(f"get_promo_counts - {e}")
        return None

async def get_reg_today():
    try:
        now = datetime.now()
        time0 = now.replace(hour=0, minute=0, second=0, microsecond=0)
        async with async_session() as session:
            result = await session.execute(
                select(func.count()).select_from(User).where(User.date_reg >= time0)
            )
            count = result.scalar()
        return count
    except Exception as e:
            logging.error(f"get_reg_today = {e}")
            return None

async def get_reg_alltime():
    try:
        async with async_session() as session:
            result = await session.execute(
                select(func.count()).select_from(User))
            count = result.scalar()
        return count
    except Exception as e:
            logging.error(f"get_reg_alltime = {e}")
            return None


async def insert_influencer(tg_id: int, promo_code: str):
    try:
        async with async_session() as session:
            existing_user = await session.scalars(
                select(InfluencersID).where(InfluencersID.tg_id == tg_id)
            )
            user = existing_user.first()

            if user:
                await session.execute(
                    update(InfluencersID)
                    .where(InfluencersID.tg_id == tg_id)
                    .values(promo_code=promo_code)
                )
            else:
                new_user = InfluencersID(tg_id=tg_id, promo_code=promo_code)
                session.add(new_user)
            await session.commit()
            return True
    except Exception as e:
            logging.error(f"insert_influencer = {e}")
            return None

async def get_all_influencers():
    try:
        async with async_session() as session:
            result = await session.execute(select(InfluencersID))
            influencers = result.scalars().all()
        return influencers
    except Exception as e:
        logger.error(f"get_all_influencers - {e}")

async def get_promo_code_by_tg_id(tg_id: int):
    try:
        async with async_session() as session:
            result = await session.execute(
                select(InfluencersID.promo_code).where(InfluencersID.tg_id == tg_id)
            )
            promo_code = result.scalar_one_or_none()  #
        return promo_code
    except Exception as e:
        logger.error(f"get_promo_code_by_tg_id - Ошибка при поиске tg_id={tg_id}: {e}")
        return None

async def count_users_by_promo(promo_code: str):
    try:
        async with async_session() as session:
            influencer_subquery = select(Influencer.tg_id).where(Influencer.promo == promo_code)
            result = await session.execute(
                select(func.count()).where(UserPayed.tg_id.in_(influencer_subquery))
            )
            count = result.scalar_one()
        return count
    except Exception as e:
        logger.error(f"count_users_by_promo - {e}")
        return None


async def get_users_report_influencer(promo_code: str):
    try:
        async with async_session() as session:
            j = join(UserPayed, UserOrder, UserPayed.tg_id == UserOrder.tg_id)
            query = (
                select(
                    UserOrder.tg_id,
                    UserOrder.date_reg,
                    UserOrder.date_exp,
                    UserOrder.price_plan,
                    UserOrder.name,
                    UserOrder.email
                )
                .select_from(j)
                .where(
                    UserPayed.tg_id.in_(
                        select(Influencer.tg_id).where(Influencer.promo == promo_code)
                    )
                )
            )

            result = await session.execute(query)
            rows = result.all()
    except Exception as e:
        logger.error(f" users report influencer, step 1 - {e}")
    try:
        data = []
        for row in rows:
            data.append({
                'tg_id': row[0],
                'date_start': row[1],
                'date_exp': row[2],
                'price_plan': row[3],
                'name': row[4],
                'email': row[5],
            })

        df = pd.DataFrame(data, columns=[
            'tg_id',
            'date_start',
            'date_exp',
            'price_plan',
            'name',
            'email',
        ])

        with BytesIO() as buffer:
            df.to_excel(buffer, index=False)
            buffer.seek(0)
            return buffer.getvalue()

    except Exception as e:
        logger.error(f"user report influencer {promo_code}, step 2 -  {e}")
        return None


async def getxls_payed_today():
    try:
        now = datetime.now()
        time0 = now.replace(hour=0, minute=0, second=0, microsecond=0)
        async with async_session() as session:
            result = await session.execute(
            select(
                UserPayed.tg_id,
                UserPayed.date_start,
                UserPayed.date_exp,
                UserPayed.price_plan,
                UserOrder.name,
                UserOrder.email,
                Influencer.promo
            ).join(UserOrder, UserPayed.tg_id == UserOrder.tg_id)
            .join(Influencer, UserPayed.tg_id == Influencer.tg_id)
            .where(UserPayed.date_start>=time0)
            )
            rows = result.all()
    except Exception as e:
        logger.error(f"get xls today admin 1 step, read db - {e}")
        return None

    try:
        df = pd.DataFrame(rows, columns=[
            'tg_id',
            'date_start',
            'date_exp',
            'price_plan',
            'name',
            'email',
            'promo'
        ])

        with BytesIO() as buffer:
            df.to_excel(buffer, index=False)
            buffer.seek(0)
            return buffer.getvalue()
    except Exception as e:
        logger.error(f"get xls today admin 2 step compress - {e}")
        return None


async def get_funnel_survey_results(tg_id: int) -> Optional[Dict[str, Any]]:
    """Отримати результати анкети користувача з воронки"""
    try:
        from database.models import FunnelProgress
        async with async_session() as session:
            result = await session.execute(
                select(FunnelProgress).where(FunnelProgress.tg_id == tg_id)
            )
            progress = result.scalar_one_or_none()
            
            if progress and progress.data:
                import json
                data = json.loads(progress.data)
                survey = {
                    "name": data.get("name"),
                    "experience": data.get("experience"),
                    "pain_points": data.get("pain_points"),
                    "goal": data.get("goal"),
                    "funnel_completed": data.get("funnel_completed", False),
                    "survey_started": data.get("survey_started", False),
                    "stage": progress.stage
                }
                return survey
            return None
    except Exception as e:
        logger.error(f"Помилка отримання результатів анкети для {tg_id}: {e}")
        return None


async def get_all_funnel_statistics() -> Dict[str, Any]:
    """Отримати повну статистику воронки"""
    try:
        from database.models import FunnelProgress
        async with async_session() as session:
            result = await session.execute(select(FunnelProgress))
            all_progress = result.scalars().all()
            
            import json
            total_users = len(all_progress)
            completed = 0
            in_survey = 0
            by_stage = {}
            by_experience = {}
            by_pain = {}
            by_goal = {}
            
            for progress in all_progress:
                try:
                    data = json.loads(progress.data)
                    
                    # Статус воронки
                    if data.get("funnel_completed"):
                        completed += 1
                    if data.get("survey_started"):
                        in_survey += 1
                    
                    # Розподіл по стадіях
                    stage = progress.stage or "unknown"
                    by_stage[stage] = by_stage.get(stage, 0) + 1
                    
                    # Досвід
                    exp = data.get("experience")
                    if exp:
                        by_experience[exp] = by_experience.get(exp, 0) + 1
                    
                    # Болі
                    pain = data.get("pain_points")
                    if pain:
                        by_pain[pain] = by_pain.get(pain, 0) + 1
                    
                    # Цілі
                    goal = data.get("goal")
                    if goal:
                        by_goal[goal] = by_goal.get(goal, 0) + 1
                except:
                    continue
            
            return {
                "total_users": total_users,
                "completed": completed,
                "in_survey": in_survey,
                "in_progress": total_users - completed,
                "by_stage": by_stage,
                "by_experience": by_experience,
                "by_pain": by_pain,
                "by_goal": by_goal,
                "completion_rate": round(completed / total_users * 100, 1) if total_users > 0 else 0
            }
    except Exception as e:
        logger.error(f"Помилка отримання статистики воронки: {e}")
        return {}


