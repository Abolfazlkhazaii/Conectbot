import asyncio
import time
from datetime import datetime
from utils.database import Database
from utils.pinger import Pinger

class ConfigScheduler:
    def __init__(self, db: Database, check_interval: int = 300):  # 5 دقیقه
        self.db = db
        self.check_interval = check_interval
        self.is_running = False
    
    async def start(self):
        """شروع زمان‌بند"""
        self.is_running = True
        while self.is_running:
            try:
                await self.check_all_configs()
                print(f"[{datetime.now()}] بررسی کانفیگ‌ها انجام شد.")
            except Exception as e:
                print(f"[{datetime.now()}] خطا در بررسی: {e}")
            
            await asyncio.sleep(self.check_interval)
    
    async def check_all_configs(self):
        """بررسی وضعیت همه کانفیگ‌ها"""
        configs = self.db.get_all_configs()
        
        for config in configs:
            try:
                # استخراج هاست و پورت از کانفیگ
                content = ""
                file_path = config.get("file_path")
                if file_path:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                
                host, port = Pinger.extract_host_from_config(content)
                
                if host:
                    # بررسی پینگ
                    online, ping = Pinger.check_ping(host, port, timeout=5)
                    
                    # بروزرسانی در دیتابیس
                    self.db.update_config_status(config["id"], online, ping)
                    
                    # تاخیر بین چک کردن‌ها
                    await asyncio.sleep(1)
                    
            except Exception as e:
                print(f"خطا در بررسی کانفیگ {config.get('id')}: {e}")
                continue
    
    def stop(self):
        """توقف زمان‌بند"""
        self.is_running = False