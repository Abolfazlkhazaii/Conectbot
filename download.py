from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from utils.database import Database
from config import DAILY_DOWNLOAD_LIMIT_NORMAL, DAILY_DOWNLOAD_LIMIT_VIP

class DownloadHandler:
    def __init__(self, db: Database):
        self.db = db
    
    async def download_menu_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """منوی دریافت"""
        query = update.callback_query
        
        keyboard = [
            [
                InlineKeyboardButton("🔐 دریافت کانفیگ", callback_data="download_config"),
                InlineKeyboardButton("🌐 دریافت پروکسی", callback_data="download_proxy")
            ],
            [
                InlineKeyboardButton("📊 فیلتر پیشرفته", callback_data="advanced_filter"),
                InlineKeyboardButton("🔍 جستجو", callback_data="search_config")
            ],
            [InlineKeyboardButton("🔙 بازگشت", callback_data="back_to_main")]
        ]
        
        text = """
        📥 **منوی دریافت**
        
        لطفاً نوع مورد نیاز خود را انتخاب کنید:
        
        • **کانفیگ:** برای اتصال مستقیم
        • **پروکسی:** برای مرورگر و برنامه‌ها
        • **فیلتر پیشرفته:** فیلتر بر اساس کشور، پینگ و...
        • **جستجو:** جستجوی کانفیگ خاص
        """
        
        await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    
    async def handle_download_config(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """دریافت کانفیگ"""
        query = update.callback_query
        user_id = query.from_user.id
        
        # بررسی محدودیت دانلود
        user = self.db.get_user(user_id)
        download_limit = DAILY_DOWNLOAD_LIMIT_VIP if user["status"] == "vip" else DAILY_DOWNLOAD_LIMIT_NORMAL
        
        if user["daily_download"] >= download_limit:
            await query.message.edit_text(
                f"⚠️ **محدودیت دانلود**\n\nشما امروز به حداکثر تعداد دانلود مجاز ({download_limit}) رسیده‌اید.\n\n"
                f"🔄 **آپگرید به ویژه:** دانلود نامحدود",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("💎 ارتقاء به ویژه", callback_data="upgrade_vip")],
                    [InlineKeyboardButton("🔙 بازگشت", callback_data="download_menu")]
                ])
            )
            return
        
        # دریافت کانفیگ‌های فعال
        filters = {}
        if user["status"] != "vip":
            filters["country"] = "unknown"  # برای کاربران عادی کشور نشان داده نمی‌شود
        
        configs = self.db.get_all_configs(filters)
        
        if not configs:
            await query.message.edit_text(
                "⚠️ **کانفیگی یافت نشد**\n\nدر حال حاضر هیچ کانفیگ فعالی موجود نیست.\n\n"
                "لطفاً بعداً مجدداً تلاش کنید یا خودتان کانفیگ ارسال کنید.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📤 ارسال کانفیگ", callback_data="upload_menu")]])
            )
            return
        
        # انتخاب ۳ کانفیگ تصادفی
        import random
        selected_configs = random.sample(configs, min(3, len(configs)))
        
        # ایجاد دکمه‌ها برای کانفیگ‌ها
        keyboard = []
        for config in selected_configs:
            emoji = "🟢" if config.get("online") else "🔴"
            ping = config.get("ping", "N/A")
            display_name = config.get("display_name", "کانفیگ")
            
            btn_text = f"{emoji} {display_name} ({ping}ms)"
            keyboard.append([InlineKeyboardButton(btn_text, callback_data=f"download_{config['id']}")])
        
        keyboard.append([InlineKeyboardButton("🔄 کانفیگ‌های بیشتر", callback_data="more_configs")])
        keyboard.append([InlineKeyboardButton("🔙 بازگشت", callback_data="download_menu")])
        
        # متن پیام
        remaining = download_limit - user["daily_download"]
        text = f"""
        📥 **انتخاب کانفیگ**
        
        {len(configs)} کانفیگ فعال موجود است.
        
        🔸 وضعیت: 🟢 آنلاین | 🔴 آفلاین
        🔸 باقیمانده امروز: {remaining} از {download_limit}
        {"💎 **حساب ویژه:** فیلتر کشور فعال" if user["status"] == "vip" else ""}
        
        یک کانفیگ انتخاب کنید:
        """
        
        await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    
    async def send_config_file(self, update: Update, context: ContextTypes.DEFAULT_TYPE, config_id: str):
        """ارسال فایل کانفیگ به کاربر"""
        query = update.callback_query
        user_id = query.from_user.id
        
        # دریافت کانفیگ از دیتابیس
        config = self.db.get_config(config_id)
        if not config:
            await query.answer("کانفیگ یافت نشد!", show_alert=True)
            return
        
        # افزایش شمارنده دانلود
        self.db.increment_download(config_id)
        
        # افزایش دانلود روزانه کاربر
        user = self.db.get_user(user_id)
        self.db.update_user(user_id, {"daily_download": user["daily_download"] + 1})
        
        # خواندن فایل کانفیگ
        try:
            file_path = config.get("file_path")
            with open(file_path, 'rb') as f:
                file_content = f.read()
            
            # ارسال فایل
            await context.bot.send_document(
                chat_id=user_id,
                document=file_content,
                filename=f"{config['display_name']}.conf",
                caption=f"""
                🔐 **{config['display_name']}**
                
                📊 مشخصات:
                • کشور: {config.get('country', 'نامشخص')}
                • پروتکل: {config.get('protocol', 'نامشخص')}
                • پینگ: {config.get('ping', 'N/A')}ms
                • وضعیت: {'🟢 آنلاین' if config.get('online') else '🔴 آفلاین'}
                • دانلودها: {config.get('download_count', 0)}
                
                ⭐ اگر کانفیگ خوب بود، به آن امتیاز دهید.
                """,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("⭐ امتیاز دهید", callback_data=f"rate_{config_id}")],
                    [InlineKeyboardButton("📥 کانفیگ بیشتر", callback_data="download_config")]
                ])
            )
            
            await query.answer("کانفیگ ارسال شد! ✅")
            
        except Exception as e:
            await query.answer("خطا در ارسال کانفیگ!", show_alert=True)