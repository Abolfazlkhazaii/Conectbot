import re
import random
import string
from datetime import datetime
from typing import Tuple, Optional

class ConfigFormatter:
    # لیست اسامی پیشفرض برای کانفیگ‌ها
    DEFAULT_NAMES = [
        "سرور پرسرعت", "کانفیگ طلایی", "اتصال پایدار", "لینک ویژه",
        "پروکسی قوی", "کانال پرسرعت", "سرور خصوصی", "اتصال امن"
    ]
    
    @staticmethod
    def generate_filename(user_id: int, original_name: str = "") -> Tuple[str, str]:
        """تولید نام فایل و نام نمایشی برای کانفیگ"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        random_str = ''.join(random.choices(string.ascii_lowercase + string.digits, k=4))
        
        # استخراج پسوند فایل
        if '.' in original_name:
            ext = original_name.split('.')[-1]
            if len(ext) > 10:  # جلوگیری از پسوندهای طولانی
                ext = "conf"
        else:
            ext = "conf"
        
        # نام فایل نهایی
        filename = f"CFG_{user_id}_{timestamp}_{random_str}.{ext}"
        
        # نام نمایشی
        display_name = random.choice(ConfigFormatter.DEFAULT_NAMES)
        
        return filename, display_name
    
    @staticmethod
    def extract_config_info(content: str) -> dict:
        """استخراج اطلاعات از محتوای کانفیگ"""
        info = {
            "country": "unknown",
            "protocol": "unknown",
            "security": "unknown"
        }
        
        # تشخیص کشور
        country_patterns = {
            "آلمان": ["de", "germany", "deutschland"],
            "آمریکا": ["us", "usa", "united states"],
            "ترکیه": ["tr", "turkey", "turkiye"],
            "فرانسه": ["fr", "france"],
            "هلند": ["nl", "netherlands"],
            "کانادا": ["ca", "canada"],
            "انگلیس": ["uk", "gb", "england", "united kingdom"],
            "ایران": ["ir", "iran"]
        }
        
        content_lower = content.lower()
        for country, patterns in country_patterns.items():
            if any(pattern in content_lower for pattern in patterns):
                info["country"] = country
                break
        
        # تشخیص پروتکل
        protocols = {
            "vmess": ["vmess"],
            "vless": ["vless"],
            "trojan": ["trojan"],
            "shadowsocks": ["ss", "shadowsocks"],
            "wireguard": ["wireguard"],
            "openvpn": ["openvpn"]
        }
        
        for protocol, keywords in protocols.items():
            if any(keyword in content_lower for keyword in keywords):
                info["protocol"] = protocol
                break
        
        return info