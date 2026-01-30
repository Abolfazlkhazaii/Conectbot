import subprocess
import socket
import time
from typing import Optional, Tuple

class Pinger:
    @staticmethod
    def check_ping(host: str, port: Optional[int] = None, timeout: int = 5) -> Tuple[bool, Optional[int]]:
        """
        بررسی وضعیت سرور
        اگر پورت داده شده باشد، TCP ping انجام می‌دهد
        در غیر اینصورت ICMP ping
        """
        if port:
            return Pinger._tcp_ping(host, port, timeout)
        else:
            return Pinger._icmp_ping(host, timeout)
    
    @staticmethod
    def _tcp_ping(host: str, port: int, timeout: int) -> Tuple[bool, Optional[int]]:
        """TCP ping برای بررسی پورت"""
        try:
            start_time = time.time()
            sock = socket.create_connection((host, port), timeout=timeout)
            sock.close()
            ping_time = int((time.time() - start_time) * 1000)  # میلی‌ثانیه
            return True, ping_time
        except (socket.timeout, ConnectionRefusedError, OSError):
            return False, None
    
    @staticmethod
    def _icmp_ping(host: str, timeout: int) -> Tuple[bool, Optional[int]]:
        """ICMP ping با استفاده از دستور سیستم"""
        try:
            # برای لینوکس
            param = "-c 1 -W {}".format(timeout)
            command = "ping {} {}".format(param, host)
            
            output = subprocess.run(command, shell=True, capture_output=True, text=True)
            
            if output.returncode == 0:
                # استخراج زمان از خروجی
                lines = output.stdout.split('\n')
                for line in lines:
                    if "time=" in line:
                        time_str = line.split("time=")[1].split(" ")[0]
                        return True, int(float(time_str))
            return False, None
        except Exception:
            return False, None
    
    @staticmethod
    def extract_host_from_config(config_content: str) -> Tuple[Optional[str], Optional[int]]:
        """استخراج هاست و پورت از کانفیگ"""
        try:
            # الگوهای مختلف برای انواع کانفیگ
            lines = config_content.split('\n')
            host, port = None, None
            
            for line in lines:
                line_lower = line.lower()
                if '"host"' in line_lower or '"address"' in line_lower or 'host:' in line_lower:
                    # استخراج هاست
                    parts = line.split(':')
                    if len(parts) > 1:
                        host = parts[1].strip().strip('", ')
                
                if '"port"' in line_lower or 'port:' in line_lower:
                    # استخراج پورت
                    parts = line.split(':')
                    if len(parts) > 1:
                        try:
                            port = int(parts[1].strip().strip('", '))
                        except ValueError:
                            pass
            
            return host, port
        except Exception:
            return None, None