import re

class ConfigValidator:
    @staticmethod
    def is_valid_content(content: str) -> bool:
        """اعتبارسنجی محتوای کانفیگ"""
        if not content or len(content) < 10:
            return False
        
        # الگوهای رایج در کانفیگ‌ها
        patterns = [
            r'vless://', r'vmess://', r'trojan://', r'ss://',
            r'host.*:', r'port.*:', r'address.*:', 
            r'\{.*\}',  # JSON
            r'proxies:', r'proxy-groups:',  # Clash
            r'\[.*\]',  # Ini style
        ]
        
        content_lower = content.lower()
        
        # بررسی وجود حداقل یکی از الگوها
        for pattern in patterns:
            if re.search(pattern, content_lower):
                return True
        
        return False
    
    @staticmethod
    def validate_proxy(content: str) -> bool:
        """اعتبارسنجی پروکسی"""
        patterns = [
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}:\d+',  # IP:Port
            r'https?://[^\s]+',  # URL
            r'socks[45]://[^\s]+',  # SOCKS
        ]
        
        for pattern in patterns:
            if re.search(pattern, content):
                return True
        
        return False
    
    @staticmethod
    def extract_basic_info(content: str) -> dict:
        """استخراج اطلاعات پایه از کانفیگ"""
        info = {
            "has_auth": False,
            "has_tls": False,
            "has_ws": False,
            "estimated_speed": "medium"
        }
        
        content_lower = content.lower()
        
        # بررسی TLS
        if any(x in content_lower for x in ['tls', 'security', 'encryption']):
            info["has_tls"] = True
        
        # بررسی WebSocket
        if any(x in content_lower for x in ['ws', 'websocket', 'network.*ws']):
            info["has_ws"] = True
        
        # بررسی احراز هویت
        if any(x in content_lower for x in ['password', 'auth', 'uuid', 'id']):
            info["has_auth"] = True
        
        return info