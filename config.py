import os

# توکن ربات تلگرام
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"

# شناسه ادمین (عدد)
ADMIN_IDS = [123456789, 987654321]  # جایگزین کن با ID واقعی

# تنظیمات GitHub
GITHUB_TOKEN = "YOUR_GITHUB_TOKEN"
GITHUB_REPO = "yourusername/reponame"
GITHUB_BRANCH = "main"

# محدودیت‌ها
DAILY_UPLOAD_LIMIT = 5
DAILY_DOWNLOAD_LIMIT_NORMAL = 3
DAILY_DOWNLOAD_LIMIT_VIP = 10
UPLOAD_FILE_SIZE_LIMIT = 524288  # 512KB

# امتیازها
XP_UPLOAD = 10
XP_INVITE = 15

# مسیرهای فایل
DATA_DIR = "data"
USERS_FILE = os.path.join(DATA_DIR, "users.json")
CONFIGS_FILE = os.path.join(DATA_DIR, "configs.json")
PROXIES_FILE = os.path.join(DATA_DIR, "proxies.json")
TEMP_DIR = os.path.join(DATA_DIR, "temp")