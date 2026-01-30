import json
import os
from datetime import datetime
from typing import Dict, List, Any
import uuid

class Database:
    def __init__(self, users_file: str, configs_file: str, proxies_file: str):
        self.users_file = users_file
        self.configs_file = configs_file
        self.proxies_file = proxies_file
        self._ensure_files_exist()
    
    def _ensure_files_exist(self):
        os.makedirs(os.path.dirname(self.users_file), exist_ok=True)
        for file in [self.users_file, self.configs_file, self.proxies_file]:
            if not os.path.exists(file):
                with open(file, 'w', encoding='utf-8') as f:
                    json.dump({}, f)
    
    def _read_json(self, file_path: str) -> Dict:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
    
    def _write_json(self, file_path: str, data: Dict):
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    # مدیریت کاربران
    def get_user(self, user_id: int) -> Dict:
        users = self._read_json(self.users_file)
        user = users.get(str(user_id))
        if not user:
            user = {
                "user_id": user_id,
                "status": "normal",
                "xp": 0,
                "invites": 0,
                "invited_by": None,
                "daily_upload": 0,
                "daily_download": 0,
                "upload_count": 0,
                "download_count": 0,
                "vip_until": None,
                "join_date": datetime.now().isoformat(),
                "last_active": datetime.now().isoformat()
            }
            users[str(user_id)] = user
            self._write_json(self.users_file, users)
        return user
    
    def update_user(self, user_id: int, data: Dict):
        users = self._read_json(self.users_file)
        if str(user_id) not in users:
            self.get_user(user_id)  # ایجاد کاربر اگر وجود ندارد
            users = self._read_json(self.users_file)
        
        users[str(user_id)].update(data)
        users[str(user_id)]["last_active"] = datetime.now().isoformat()
        self._write_json(self.users_file, users)
    
    def add_xp(self, user_id: int, xp: int):
        user = self.get_user(user_id)
        self.update_user(user_id, {"xp": user["xp"] + xp})
    
    # مدیریت کانفیگ‌ها
    def add_config(self, config_data: Dict) -> str:
        configs = self._read_json(self.configs_file)
        config_id = str(uuid.uuid4())[:8]
        
        config_data["id"] = config_id
        config_data["upload_date"] = datetime.now().isoformat()
        config_data["download_count"] = 0
        config_data["rating"] = 0
        config_data["votes"] = 0
        config_data["status"] = "active"
        config_data["last_check"] = None
        config_data["ping"] = None
        
        configs[config_id] = config_data
        self._write_json(self.configs_file, configs)
        return config_id
    
    def get_config(self, config_id: str) -> Dict:
        configs = self._read_json(self.configs_file)
        return configs.get(config_id)
    
    def get_all_configs(self, filters: Dict = None) -> List[Dict]:
        configs = self._read_json(self.configs_file)
        result = []
        
        for config in configs.values():
            if config.get("status") != "active":
                continue
            
            if filters:
                match = True
                if filters.get("country") and config.get("country") != filters["country"]:
                    match = False
                if filters.get("max_ping") and (config.get("ping") or 999) > filters["max_ping"]:
                    match = False
                if filters.get("online_only") and config.get("online") != True:
                    match = False
                if not match:
                    continue
            
            result.append(config)
        
        return result
    
    def increment_download(self, config_id: str):
        configs = self._read_json(self.configs_file)
        if config_id in configs:
            configs[config_id]["download_count"] = configs[config_id].get("download_count", 0) + 1
            self._write_json(self.configs_file, configs)
    
    def update_config_status(self, config_id: str, online: bool, ping: int):
        configs = self._read_json(self.configs_file)
        if config_id in configs:
            configs[config_id]["online"] = online
            configs[config_id]["ping"] = ping
            configs[config_id]["last_check"] = datetime.now().isoformat()
            self._write_json(self.configs_file, configs)
    
    # مدیریت پروکسی‌ها (مشابه کانفیگ‌ها)
    def add_proxy(self, proxy_data: Dict) -> str:
        proxies = self._read_json(self.proxies_file)
        proxy_id = str(uuid.uuid4())[:8]
        
        proxy_data["id"] = proxy_id
        proxy_data["upload_date"] = datetime.now().isoformat()
        proxy_data["download_count"] = 0
        proxy_data["rating"] = 0
        proxy_data["status"] = "active"
        
        proxies[proxy_id] = proxy_data
        self._write_json(self.proxies_file, proxies)
        return proxy_id
    
    def get_all_proxies(self, filters: Dict = None) -> List[Dict]:
        proxies = self._read_json(self.proxies_file)
        # فیلتر کردن مشابه کانفیگ‌ها
        # ...
        return list(proxies.values())