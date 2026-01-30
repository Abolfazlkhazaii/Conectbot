import os
import tempfile
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler, MessageHandler, filters
from config import TEMP_DIR, UPLOAD_FILE_SIZE_LIMIT, DAILY_UPLOAD_LIMIT, XP_UPLOAD
from utils.database import Database
from utils.formatter import ConfigFormatter
from utils.validator import ConfigValidator

# حالت‌های گفتگو
UPLOAD_TYPE, UPLOAD_FILE, UPLOAD_LINK = range(3)

class UploadHandler:
    def __init__(self, db: Database):
        self.db = db
    
    async def start_upload(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """شروع فرآیند آپلود"""
        query = update.callback_query
        user_id = query.from_user.id
        
        # بررسی محدودیت روزانه
        user = self.db.get_user(user_id)
        if user["daily_upload"] >= DAILY_UPLOAD_LIMIT:
            await query.message.edit_text(
                "⚠️ **محدودیت آپلود**\n\nشما امروز به حداکثر تعداد آپلود مجاز رسیده‌اید.\nلطفاً فردا مجدداً تلاش کنید.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 بازگشت", callback_data="upload_menu")]])
            )
            return ConversationHandler.END
        
        upload_type = query.data  # upload_config یا upload_proxy
        context.user_data["upload_type"] = upload_type
        
        keyboard = [
            [InlineKeyboardButton("📁 ارسال فایل", callback_data="method_file")],
            [InlineKeyboardButton("🔗 ارسال لینک مستقیم", callback_data="method_link")],
            [InlineKeyboardButton("🔙 بازگشت", callback_data="upload_menu")]
        ]
        
        text_type = "کانفیگ" if "config" in upload_type else "پروکسی"
        
        text = f"""
        📤 **ارسال {text_type}**
        
        لطفاً روش ارسال را انتخاب کنید:
        
        ۱. **ارسال فایل:** فایل {text_type} را مستقیماً بفرستید
        ۲. **ارسال لینک:** لینک مستقیم به فایل {text_type}
        
        ⚠️ **توجه:** فایل باید کمتر از ۵۱۲ کیلوبایت باشد.
        """
        
        await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
        return UPLOAD_TYPE
    
    async def choose_method(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """انتخاب روش آپلود"""
        query = update.callback_query
        method = query.data
        
        if method == "method_file":
            text = "لطفاً فایل کانفیگ خود را ارسال کنید..."
            await query.message.edit_text(text)
            return UPLOAD_FILE
        
        elif method == "method_link":
            text = "لطفاً لینک مستقیم کانفیگ را ارسال کنید..."
            await query.message.edit_text(text)
            return UPLOAD_LINK
    
    async def handle_file(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """دریافت فایل"""
        if not update.message.document:
            await update.message.reply_text("لطفاً یک فایل ارسال کنید.")
            return UPLOAD_FILE
        
        document = update.message.document
        user_id = update.message.from_user.id
        upload_type = context.user_data.get("upload_type", "upload_config")
        
        # بررسی حجم فایل
        if document.file_size > UPLOAD_FILE_SIZE_LIMIT:
            await update.message.reply_text(
                f"⚠️ حجم فایل بیشتر از {UPLOAD_FILE_SIZE_LIMIT // 1024}KB است.\nلطفاً فایل کوچک‌تری ارسال کنید."
            )
            return UPLOAD_FILE
        
        # دانلود فایل موقت
        os.makedirs(TEMP_DIR, exist_ok=True)
        temp_file = os.path.join(TEMP_DIR, f"temp_{user_id}_{document.file_id}")
        
        file = await document.get_file()
        await file.download_to_drive(temp_file)
        
        # خواندن محتوای فایل
        try:
            with open(temp_file, 'r', encoding='utf-8') as f:
                content = f.read()
        except:
            try:
                with open(temp_file, 'r', encoding='latin-1') as f:
                    content = f.read()
            except:
                content = ""
        
        # پردازش کانفیگ
        await self._process_upload(update, context, content, document.file_name)
        
        # حذف فایل موقت
        try:
            os.remove(temp_file)
        except:
            pass
        
        return ConversationHandler.END
    
    async def handle_link(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """دریافت لینک"""
        link = update.message.text
        user_id = update.message.from_user.id
        
        # بررسی اعتبار لینک
        if not (link.startswith("http://") or link.startswith("https://")):
            await update.message.reply_text("لطفاً یک لینک معتبر ارسال کنید.")
            return UPLOAD_LINK
        
        # دانلود از لینک
        import requests
        try:
            response = requests.get(link, timeout=10)
            if response.status_code == 200:
                content = response.text
                filename = link.split("/")[-1] or "config.conf"
                await self._process_upload(update, context, content, filename)
            else:
                await update.message.reply_text("❌ خطا در دریافت فایل از لینک.")
        except Exception as e:
            await update.message.reply_text(f"❌ خطا: {str(e)}")
        
        return ConversationHandler.END
    
    async def _process_upload(self, update: Update, context: ContextTypes.DEFAULT_TYPE, 
                             content: str, original_filename: str):
        """پردازش کانفیگ آپلود شده"""
        user_id = update.message.from_user.id
        upload_type = context.user_data.get("upload_type", "upload_config")
        
        # اعتبارسنجی محتوا
        if not ConfigValidator.is_valid_content(content):
            await update.message.reply_text(
                "❌ محتوای فایل معتبر نیست.\nلطفاً یک کانفیگ یا پروکسی معتبر ارسال کنید.",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔄 تلاش مجدد", callback_data="upload_menu")]])
            )
            return
        
        # استخراج اطلاعات
        info = ConfigFormatter.extract_config_info(content)
        
        # تولید نام جدید
        new_filename, display_name = ConfigFormatter.generate_filename(user_id, original_filename)
        
        # ذخیره فایل (در نسخه واقعی باید در GitHub آپلود شود)
        # برای نمونه در فایل موقت ذخیره می‌کنیم
        saved_path = os.path.join(TEMP_DIR, new_filename)
        with open(saved_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        # ذخیره در دیتابیس
        config_data = {
            "user_id": user_id,
            "filename": new_filename,
            "original_name": original_filename,
            "display_name": display_name,
            "country": info["country"],
            "protocol": info["protocol"],
            "file_path": saved_path,  # در نسخه واقعی: لینک GitHub
            "content_preview": content[:100] + "..." if len(content) > 100 else content
        }
        
        if "config" in upload_type:
            config_id = self.db.add_config(config_data)
        else:
            config_id = self.db.add_proxy(config_data)
        
        # افزایش امتیاز کاربر
        self.db.add_xp(user_id, XP_UPLOAD)
        
        # افزایش شمارنده آپلود روزانه
        user = self.db.get_user(user_id)
        self.db.update_user(user_id, {"daily_upload": user["daily_upload"] + 1})
        
        # پیام موفقیت
        keyboard = [
            [InlineKeyboardButton("📥 دریافت کانفیگ", callback_data="download_menu")],
            [InlineKeyboardButton("🏠 صفحه اصلی", callback_data="back_to_main")]
        ]
        
        success_text = f"""
        ✅ **آپلود موفقیت‌آمیز!**
        
        🔸 نام: {display_name}
        🔸 کشور: {info['country']}
        🔸 پروتکل: {info['protocol']}
        🔸 شناسه: `{config_id}`
        
        🎉 **{XP_UPLOAD} امتیاز** به شما تعلق گرفت.
        
        کانفیگ شما پس از تأیید در لیست عمومی قرار می‌گیرد.
        """
        
        await update.message.reply_text(success_text, 
                                      reply_markup=InlineKeyboardMarkup(keyboard))
    
    async def cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """لغو عملیات"""
        await update.message.reply_text("عملیات آپلغو شد.")
        return ConversationHandler.END