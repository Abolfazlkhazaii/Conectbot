from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from config import ADMIN_IDS

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """دستور /start"""
    user = update.effective_user
    user_id = user.id
    
    # ایجاد منوی اصلی
    keyboard = [
        [
            InlineKeyboardButton("📤 ارسال کانفیگ/پروکسی", callback_data="upload_menu"),
            InlineKeyboardButton("📥 دریافت کانفیگ/پروکسی", callback_data="download_menu")
        ],
        [
            InlineKeyboardButton("👤 پروفایل من", callback_data="profile"),
            InlineKeyboardButton("⭐ بهترین‌ها", callback_data="top_configs")
        ]
    ]
    
    # اضافه کردن دکمه ادمین برای ادمین‌ها
    if user_id in ADMIN_IDS:
        keyboard.append([InlineKeyboardButton("👑 پنل مدیریت", callback_data="admin_panel")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    welcome_text = f"""
    👋 سلام {user.first_name}!
    
    به ربات اشتراک‌گذاری کانفیگ و پروکسی خوش آمدید.
    
    📊 **امکانات ربات:**
    • ارسال کانفیگ و دریافت امتیاز
    • دریافت کانفیگ‌های فعال
    • مشاهده وضعیت آنلاین/آفلاین
    • سیستم کاربر ویژه
    
    🔄 **وضعیت سرویس:** ✅ فعال
    
    از منوی زیر انتخاب کنید:
    """
    
    await update.message.reply_text(welcome_text, reply_markup=reply_markup)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """مدیریت کلیک روی دکمه‌ها"""
    query = update.callback_query
    await query.answer()
    
    if query.data == "upload_menu":
        await upload_menu(update, context)
    elif query.data == "download_menu":
        await download_menu(update, context)
    elif query.data == "profile":
        await profile_command(update, context)
    elif query.data == "admin_panel":
        await admin_panel(update, context)

async def upload_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """منوی آپلود"""
    keyboard = [
        [
            InlineKeyboardButton("📁 ارسال کانفیگ", callback_data="upload_config"),
            InlineKeyboardButton("🔗 ارسال پروکسی", callback_data="upload_proxy")
        ],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="back_to_main")]
    ]
    
    text = """
    📤 **منوی ارسال**
    
    لطفاً نوع مورد نظر را انتخاب کنید:
    
    • **کانفیگ:** فایل‌های V2Ray, Xray, Clash, etc.
    • **پروکسی:** لینک‌های HTTP/Socks پروکسی
    
    📝 **قوانین ارسال:**
    ۱. کانفیگ باید معتبر و فعال باشد
    ۲. حجم فایل حداکثر ۵۱۲ کیلوبایت
    ۳. هر کاربر حداکثر ۵ آپلود در روز
    ۴. کانفیگ‌های بن‌شده حذف خواهند شد
    """
    
    await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

async def download_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """منوی دریافت"""
    # این تابع را در handlers/download.py کامل می‌کنیم
    from handlers.download import download_menu_handler
    await download_menu_handler(update, context)