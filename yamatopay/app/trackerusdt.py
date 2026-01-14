import asyncio
from threading import Thread
from typing import Optional
import aiohttp
import json
from decimal import Decimal,ROUND_DOWN 
from typing import Dict, List, Optional
import logging
import os
from dotenv import load_dotenv
from app.redis_client import create_redis_client
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()
REDIS_PAYMENT_CHANNEL = "payment_notifications"


MY_WALLET=os.getenv("WALLET")
TRON_GRID=os.getenv("TRON_GRID")

#MY_WALLET = "TJ22qz2AGLQX5dM6yuRTuWvhH6YgMbppN4"

class TRC20PaymentTracker:
    def __init__(self, wallet_address: str, api_key=TRON_GRID):
        self.wallet = wallet_address
        self.api_key = api_key
        #self.base_url = "https://api.trongrid.io"
        self.base_url = "https://nile.trongrid.io"
        self.session = None
        self.processed_txs = set()  
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            headers={"TRON-PRO-API-KEY": self.api_key or ""}
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def get_usdt_transactions(self, only_unconfirmed: bool = False) -> List[Dict]:
        params = {
            "only_confirmed": "true", # if not only_unconfirmed else "false",
            "order_by": "block_timestamp,desc",
            "limit": 5,  
        }
        
        async with self.session.get(
            f"{self.base_url}/v1/accounts/{self.wallet}/transactions/trc20",
            params=params
        ) as resp:
            data = await resp.json()
            return data.get('data', [])

    def extract_user_id(self, amount_usdt: float) -> Optional[int]:
        #fractional = amount_usdt - int(amount_usdt)
        #user_id = int(round(fractional * 1000))
        amount_dec = Decimal(str(amount_usdt))
        fractional = amount_dec - int(amount_dec)
        user_id = int((fractional * 1000).to_integral_value(rounding=ROUND_DOWN)) 
        if 1 <= user_id <= 999:
            tail_str = f"{user_id:03d}"
            return tail_str
        return None

    async def process_single_tx(self, tx: Dict) -> Optional[Dict]:
        tx_id = tx.get('transaction_id')
        if tx_id in self.processed_txs:
            return None
            
        # USDT имеет 6 decimals
        amount_raw = int(tx.get('value', 0))
        amount_usdt = Decimal(amount_raw) / Decimal('1000000')
        
        user_id = self.extract_user_id(float(amount_usdt))
        
        if user_id:
            self.processed_txs.add(tx_id)
            
            payment = {
                'tx_id': tx_id,
                'amount': float(amount_usdt),
                'code_id': str(user_id),
                "amount_int":int(amount_usdt)
            }
            logger.info(f"✅ transaction! User #{user_id}: {payment['amount']:.3f} USDT code_id: {payment['code_id']}")
            return payment
        return None

    async def scan_payments(self) -> List[Dict]:
        txs = await self.get_usdt_transactions()
        payments = []
        tasks = [self.process_single_tx(tx) for tx in txs]
        results = await asyncio.gather(*tasks)
        
        for payment in results:
            if payment:
                payments.append(payment)
        
        return payments




class PaymentTrackerUSDT:
    def __init__(self, wallet):
        # Prefer explicit wallet; fallback to WALLET from environment
        self.wallet = wallet or MY_WALLET
        self.loop: Optional[asyncio.AbstractEventLoop] = None
        self.thread: Optional[Thread] = None
        
    def start(self):
        self.thread = Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        
    def _run_loop(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()
        
    def scan_payments(self, tg_id: int, usdt: float, code_id: str):
        if not self.loop:
            raise RuntimeError("Service not started")
        asyncio.run_coroutine_threadsafe(
            self._scan_task(tg_id, usdt, code_id), 
            self.loop
        )
        
    async def _scan_task(self, tg_id: int, usdt: float, code_id: str):
        print(f"scan_USDT, param = {tg_id}, usdt: {usdt}$")
        price_int = int(usdt)
        bool_status = False
        try:
            wallet_to_use = self.wallet or MY_WALLET
            if not wallet_to_use:
                raise RuntimeError("USDT wallet address is not configured (WALLET env or parameter)")

            async with TRC20PaymentTracker(wallet_to_use) as tracker:
                count = 0
                while count<20:
                    payments = await tracker.scan_payments()
                    for x in payments:
                        if price_int==x["amount_int"] and code_id==x["code_id"]:
                            print(f"✅  Done: {x['amount']}")
                            bool_status = True
                            count=30
                            break
                    if count<20:
                        print(f"{count}# check..")
                        await asyncio.sleep(10)
                    count +=1
            if bool_status:
                status="completed"
            else:
                status="none"
            await process_notification(
                tg_id=tg_id,
                price=usdt,
                status=status,
                code_id=code_id
            )
        except Exception as e:
            print(f"error usdt Tron ananytic: {e}")


        #from your_module import TRC20PaymentTracker  # замените на реальный импорт
        #async with TRC20PaymentTracker(self.wallet) as tracker:
        #    await tracker.scan_payments(tg_id, usdt, usd_id)
    
    async def close(self):
        if self.loop:
            self.loop.call_soon_threadsafe(self.loop.stop)
            if self.thread:
                self.thread.join(timeout=5)

async def process_notification(tg_id, price, status, code_id):
    redis_client = await create_redis_client()
    try:
        notification = {
            "type": "payment_update",
            "tg_id": tg_id,
            "payment_id": code_id,
            "status": status,
            "amount": price,
            "crypto": "yes"
        }
        await redis_client.publish(
            REDIS_PAYMENT_CHANNEL,
            json.dumps(notification)
        )
        logger.info("Notification sent to Redis for user, /Crypto/ ")
    finally:
        try:
            await redis_client.close()
        except Exception:
            pass

async def test_pay(price:float, code_id:str):
    price_int = int(price)
    try:
        async with TRC20PaymentTracker(MY_WALLET) as tracker:
            count = 0
            while count<15:
                payments = await tracker.scan_payments()
                for x in payments:
                    if price_int==x["amount_int"] and code_id==x["code_id"]:
                        print(f"✅ ПЛАТЕЖ! Done: {x['amount']}")
                        count=20
                        break
                if count<15:
                    print("check..")
                    await asyncio.sleep(10)
                count +=1
                #print(payments)
    except Exception as e:
        print(f"error usdt Tron ananytic: {e}")

if __name__=="__main__":
    asyncio.run(test_pay(20.202, "202"))
