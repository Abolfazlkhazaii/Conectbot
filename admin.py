import json
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CommandHandler, CallbackQueryHandler, MessageHandler, filters
from datetime import datetime, timedelta
from utils.database import Database
from config import ADMIN_IDS

db = Database()

def is_admin(user_id: int) -> bool:
    """بررسی آیا کاربر ادمین است"""
    return user_id in ADMIN_IDS

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """پنل مدیریت"""
    query = update.callback_query
    user_id = query.from_user.id
    
    if not is_admin(user_id):
        await query.answer("دسترسی denied! ❌", show_alert=True)
        return
    
    await query.answer()
    
    text = """
    👑 **پنل مدیریت**
    
    انتخاب کنید:
    """
    
    keyboard = [
        [InlineKeyboardButton("📊 آمار کلی", callback_data="admin_stats")],
        [
            InlineKeyboardButton("👥 مدیریت کاربران", callback_data="admin_users"),
            InlineKeyboardButton("📁 مدیریت کانفیگ", callback_data="admin_configs")
        ],
        [
            InlineKeyboardButton("💎 مدیریت ویژه", callback_data="admin_vip"),
            InlineKeyboardButton("⚠️ گزارش‌ها", callback_data="admin_reports")
        ],
        [InlineKeyboardButton("🔄 بروزرسانی دستی", callback_data="admin_manual_check")],
        [InlineKeyboardButton("🏠 صفحه اصلی", callback_data="back_to_main")]
    ]
    
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

async def admin_stats_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """آمار مدیریت"""
    query = update.callback_query
    user_id = query.from_user.id
    
    if not is_admin(user_id):
        return
    
    await query.answer()
    
    # خواندن داده‌ها
    users_data = db._read_json(db.users_file)
    configs_data = db._read_json(db.configs_file)
    proxies_data = db._read_json(db.proxies_file)
    
    # محاسبات
    total_users = len(users_data)
    vip_users = sum(1 for u in users_data.values() if u.get("status") == "vip")
    active_today = sum(1 for u in users_data.values() 
                      if datetime.now().date() == datetime.fromisoformat(u.get("last_active", "2000-01-01")).date())
    
    total_configs = len(configs_data)
    active_configs = sum(1 for c in configs_data.values() if c.get("online"))
    total_downloads = sum(c.get("download_count", 0) for c in configs_data.values())
    
    # کاربران جدید امروز
    new_today = 0
    for user in users_data.values():
        join_date = datetime.fromisoformat(user.get("join_date", "2000-01-01")).date()
        if join_date == datetime.now().date():
            new_today += 1
    
    text = f"""
    📊 **آمار مدیریت**
    
    👥 **کاربران:**
    • کل کاربران: {total_users}
    • کاربران ویژه: {vip_users}
    • فعال امروز: {active_today}
    • جدید امروز: {new_today}
    
    📁 **کانفیگ‌ها:**
    • کل کانفیگ‌ها: {total_configs}
    • کانفیگ‌های فعال: {active_configs}
    • کل دانلودها: {total_downloads}
    
    🔗 **پروکسی‌ها:** {len(proxies_data)}
    
    ⏰ **آخرین بروزرسانی:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
    """
    
    keyboard = [
        [InlineKeyboardButton("📥 خروجی JSON", callback_data="admin_export")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="admin_panel")]
    ]
    
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

async def admin_users_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """مدیریت کاربران"""
    query = update.callback_query
    user_id = query.from_user.id
    
    if not is_admin(user_id):
        return
    
    await query.answer()
    
    text = """
    👥 **مدیریت کاربران**
    
    انتخاب کنید:
    """
    
    keyboard = [
        [
            InlineKeyboardButton("🔍 جستجوی کاربر", callback_data="admin_search_user"),
            InlineKeyboardButton("📋 لیست کاربران", callback_data="admin_list_users")
        ],
        [
            InlineKeyboardButton("➕ افزودن ویژه", callback_data="admin_add_vip_menu"),
            InlineKeyboardButton("➖ حذف ویژه", callback_data="admin_remove_vip_menu")
        ],
        [InlineKeyboardButton("🚫 مسدود کردن", callback_data="admin_ban_user")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="admin_panel")]
    ]
    
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

async def admin_search_user_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """جستجوی کاربر"""
    query = update.callback_query
    user_id = query.from_user.id
    
    if not is_admin(user_id):
        return
    
    await query.answer()
    
    text = """
    🔍 **جستجوی کاربر**
    
    لطفاً شناسه کاربر را وارد کنید:
    (یا از @ ذخیره‌شده استفاده کنید)
    
    مثال: `123456789`
    """
    
    keyboard = [
        [InlineKeyboardButton("🔙 بازگشت", callback_data="admin_users")]
    ]
    
    await query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )
    
    # ذخیره وضعیت برای دریافت پیام بعدی
    context.user_data["awaiting_user_id"] = True

async def handle_user_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """دریافت شناسه کاربر برای جستجو"""
    if not context.user_data.get("awaiting_user_id"):
        return
    
    user_id = update.message.from_user.id
    if not is_admin(user_id):
        return
    
    target_user_id = update.message.text.strip()
    
    # حذف @ اگر وجود دارد
    if target_user_id.startswith('@'):
        target_user_id = target_user_id[1:]
    
    try:
        target_user_id = int(target_user_id)
    except ValueError:
        await update.message.reply_text("❌ شناسه کاربر باید عدد باشد!")
        return
    
    # جستجوی کاربر
    users_data = db._read_json(db.users_file)
    user_data = users_data.get(str(target_user_id))
    
    if not user_data:
        await update.message.reply_text(f"❌ کاربر با شناسه `{target_user_id}` یافت نشد.")
        return
    
    # فرمت‌بندی اطلاعات کاربر
    join_date = datetime.fromisoformat(user_data.get("join_date", "2000-01-01"))
    last_active = datetime.fromisoformat(user_data.get("last_active", "2000-01-01"))
    
    vip_info = ""
    if user_data.get("vip_until"):
        vip_until = datetime.fromisoformat(user_data["vip_until"])
        if vip_until > datetime.now():
            vip_days = (vip_until - datetime.now()).days
            vip_info = f"\n💎 ویژه تا: {vip_until.strftime('%Y-%m-%d')} ({vip_days} روز باقیمانده)"
    
    text = f"""
    👤 **اطلاعات کاربر**
    
    🔸 شناسه: `{target_user_id}`
    🔸 وضعیت: {'💎 ویژه' if user_data['status'] == 'vip' else '👤 عادی'}
    🔸 امتیاز: {user_data.get('xp', 0)}
    🔸 دعوت‌ها: {user_data.get('invites', 0)}
    {vip_info}
    
    📊 **آمار:**
    • آپلود کل: {user_data.get('upload_count', 0)}
    • دانلود کل: {user_data.get('download_count', 0)}
    • آپلود امروز: {user_data.get('daily_upload', 0)}
    • دانلود امروز: {user_data.get('daily_download', 0)}
    
    📅 **تاریخ‌ها:**
    • عضویت: {join_date.strftime('%Y-%m-%d %H:%M')}
    • آخرین فعالیت: {last_active.strftime('%Y-%m-%d %H:%M')}
    """
    
    keyboard = [
        [
            InlineKeyboardButton("💎 افزودن ویژه", callback_data=f"admin_add_vip_{target_user_id}"),
            InlineKeyboardButton("🚫 حذف ویژه", callback_data=f"admin_remove_vip_{target_user_id}")
        ],
        [InlineKeyboardButton("📊 ریست آمار روزانه", callback_data=f"admin_reset_daily_{target_user_id}")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="admin_users")]
    ]
    
    await update.message.reply_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )
    
    # پاک کردن وضعیت
    context.user_data["awaiting_user_id"] = False

async def admin_add_vip_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """افزودن کاربر ویژه"""
    query = update.callback_query
    admin_id = query.from_user.id
    
    if not is_admin(admin_id):
        return
    
    # استخراج شناسه کاربر از callback_data
    callback_data = query.data
    if not callback_data.startswith("admin_add_vip_"):
        return
    
    try:
        target_user_id = int(callback_data.replace("admin_add_vip_", ""))
    except ValueError:
        await query.answer("❌ شناسه کاربر نامعتبر!", show_alert=True)
        return
    
    # ذخیره شناسه کاربر در context
    context.user_data["vip_user_id"] = target_user_id
    
    keyboard = [
        [
            InlineKeyboardButton("۷ روز", callback_data="vip_days_7"),
            InlineKeyboardButton("۱۴ روز", callback_data="vip_days_14"),
            InlineKeyboardButton("۳۰ روز", callback_data="vip_days_30")
        ],
        [
            InlineKeyboardButton("۹۰ روز", callback_data="vip_days_90"),
            InlineKeyboardButton("۱۸۰ روز", callback_data="vip_days_180"),
            InlineKeyboardButton("۳۶۵ روز", callback_data="vip_days_365")
        ],
        [InlineKeyboardButton("🔙 بازگشت", callback_data=f"admin_search_user_{target_user_id}")]
    ]
    
    text = f"""
    💎 **افزودن کاربر ویژه**
    
    کاربر: `{target_user_id}`
    
    لطفاً مدت زمان ویژه را انتخاب کنید:
    """
    
    await query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def admin_add_vip_days_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تعیین مدت زمان ویژه"""
    query = update.callback_query
    admin_id = query.from_user.id
    
    if not is_admin(admin_id):
        return
    
    # استخراج تعداد روزها
    callback_data = query.data
    days = int(callback_data.replace("vip_days_", ""))
    
    target_user_id = context.user_data.get("vip_user_id")
    if not target_user_id:
        await query.answer("❌ خطا در دریافت اطلاعات!", show_alert=True)
        return
    
    # محاسبه تاریخ انقضا
    vip_until = datetime.now() + timedelta(days=days)
    
    # بروزرسانی کاربر
    users_data = db._read_json(db.users_file)
    if str(target_user_id) not in users_data:
        await query.answer("❌ کاربر یافت نشد!", show_alert=True)
        return
    
    users_data[str(target_user_id)]["status"] = "vip"
    users_data[str(target_user_id)]["vip_until"] = vip_until.isoformat()
    
    # ذخیره تغییرات
    db._write_json(db.users_file, users_data)
    
    # ارسال پیام به کاربر
    try:
        await context.bot.send_message(
            chat_id=target_user_id,
            text=f"""
            🎉 **تبریک!**
            
            شما توسط ادمین به کاربر ویژه ارتقاء یافتید!
            
            💎 **ویژه تا:** {vip_until.strftime('%Y-%m-%d')}
            📅 **مدت:** {days} روز
            
            از امکانات ویژه لذت ببرید!
            """,
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"خطا در ارسال پیام به کاربر: {e}")
    
    await query.answer(f"✅ کاربر {target_user_id} برای {days} روز ویژه شد!", show_alert=True)
    
    # بازگشت به منوی قبلی
    await admin_search_user_handler(update, context)

async def admin_remove_vip_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """حذف کاربر ویژه"""
    query = update.callback_query
    admin_id = query.from_user.id
    
    if not is_admin(admin_id):
        return
    
    # استخراج شناسه کاربر
    callback_data = query.data
    target_user_id = int(callback_data.replace("admin_remove_vip_", ""))
    
    # بروزرسانی کاربر
    users_data = db._read_json(db.users_file)
    if str(target_user_id) not in users_data:
        await query.answer("❌ کاربر یافت نشد!", show_alert=True)
        return
    
    users_data[str(target_user_id)]["status"] = "normal"
    users_data[str(target_user_id)]["vip_until"] = None
    
    # ذخیره تغییرات
    db._write_json(db.users_file, users_data)
    
    # ارسال پیام به کاربر
    try:
        await context.bot.send_message(
            chat_id=target_user_id,
            text="""
            ⚠️ **تغییر وضعیت**
            
            وضعیت ویژه شما توسط ادمین لغو شد.
            
            برای اطلاعات بیشتر با پشتیبانی تماس بگیرید.
            """,
            parse_mode="Markdown"
        )
    except Exception:
        pass
    
    await query.answer(f"✅ وضعیت ویژه کاربر {target_user_id} لغو شد!", show_alert=True)
    
    # بازگشت به منوی قبلی
    await admin_search_user_handler(update, context)

async def admin_configs_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """مدیریت کانفیگ‌ها"""
    query = update.callback_query
    user_id = query.from_user.id
    
    if not is_admin(user_id):
        return
    
    await query.answer()
    
    text = """
    📁 **مدیریت کانفیگ‌ها**
    
    انتخاب کنید:
    """
    
    keyboard = [
        [InlineKeyboardButton("🗑️ حذف کانفیگ آفلاین", callback_data="admin_delete_offline")],
        [InlineKeyboardButton("⚠️ حذف کانفیگ بن‌شده", callback_data="admin_delete_banned")],
        [InlineKeyboardButton("📊 آمار کانفیگ‌ها", callback_data="admin_configs_stats")],
        [InlineKeyboardButton("🔍 بررسی دستی کانفیگ", callback_data="admin_check_config")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="admin_panel")]
    ]
    
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

async def admin_delete_offline_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """حذف کانفیگ‌های آفلاین"""
    query = update.callback_query
    user_id = query.from_user.id
    
    if not is_admin(user_id):
        return
    
    await query.answer()
    
    # خواندن کانفیگ‌ها
    configs_data = db._read_json(db.configs_file)
    
    # پیدا کردن کانفیگ‌های آفلاین
    offline_configs = []
    for config_id, config in configs_data.items():
        if not config.get("online", False):
            # بررسی تاریخ آخرین چک
            last_check = config.get("last_check")
            if last_check:
                last_check_date = datetime.fromisoformat(last_check)
                if (datetime.now() - last_check_date).days > 3:  # آفلاین بیش از ۳ روز
                    offline_configs.append(config_id)
    
    if not offline_configs:
        text = "✅ هیچ کانفیگ آفلاین قدیمی یافت نشد."
    else:
        # حذف کانفیگ‌ها
        for config_id in offline_configs:
            # حذف فایل فیزیکی (اگر وجود دارد)
            file_path = configs_data[config_id].get("file_path")
            try:
                import os
                if file_path and os.path.exists(file_path):
                    os.remove(file_path)
            except:
                pass
            
            # حذف از دیتابیس
            del configs_data[config_id]
        
        # ذخیره تغییرات
        db._write_json(db.configs_file, configs_data)
        
        text = f"""
        🗑️ **حذف کانفیگ‌های آفلاین**
        
        تعداد کانفیگ‌های حذف شده: {len(offline_configs)}
        
        شناسه‌های حذف شده:
        {', '.join(offline_configs[:10])}{'...' if len(offline_configs) > 10 else ''}
        """
    
    keyboard = [
        [InlineKeyboardButton("🔙 بازگشت", callback_data="admin_configs")]
    ]
    
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

async def admin_export_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """خروجی گرفتن از داده‌ها"""
    query = update.callback_query
    user_id = query.from_user.id
    
    if not is_admin(user_id):
        return
    
    await query.answer()
    
    # خواندن تمام داده‌ها
    users_data = db._read_json(db.users_file)
    configs_data = db._read_json(db.configs_file)
    proxies_data = db._read_json(db.proxies_file)
    
    # ایجاد فایل JSON
    export_data = {
        "export_date": datetime.now().isoformat(),
        "users_count": len(users_data),
        "configs_count": len(configs_data),
        "proxies_count": len(proxies_data),
        "users": users_data,
        "configs": configs_data,
        "proxies": proxies_data
    }
    
    # ذخیره فایل موقت
    import tempfile
    import json
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        json.dump(export_data, f, indent=2, ensure_ascii=False)
        temp_file = f.name
    
    # ارسال فایل
    try:
        with open(temp_file, 'rb') as f:
            await context.bot.send_document(
                chat_id=user_id,
                document=f,
                filename=f"export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                caption="📥 خروجی کامل داده‌ها"
            )
        
        # حذف فایل موقت
        import os
        os.unlink(temp_file)
        
    except Exception as e:
        await query.message.edit_text(f"❌ خطا در ایجاد خروجی: {str(e)}")
    
    await query.message.delete()

async def admin_manual_check_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """بروزرسانی دستی وضعیت کانفیگ‌ها"""
    query = update.callback_query
    user_id = query.from_user.id
    
    if not is_admin(user_id):
        return
    
    await query.answer()
    
    # خواندن کانفیگ‌ها
    configs_data = db._read_json(db.configs_file)
    total_configs = len(configs_data)
    
    text = f"""
    🔄 **بروزرسانی دستی**
    
    در حال بررسی {total_configs} کانفیگ...
    
    ⏳ لطفاً منتظر بمانید...
    """
    
    await query.message.edit_text(text)
    
    # بررسی کانفیگ‌ها
    from utils.pinger import Pinger
    checked = 0
    online = 0
    
    for config_id, config in configs_data.items():
        try:
            # خواندن محتوا
            file_path = config.get("file_path")
            if file_path:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # استخراج هاست و پورت
                host, port = Pinger.extract_host_from_config(content)
                
                if host:
                    # بررسی وضعیت
                    is_online, ping = Pinger.check_ping(host, port, timeout=3)
                    
                    # بروزرسانی
                    config["online"] = is_online
                    config["ping"] = ping
                    config["last_check"] = datetime.now().isoformat()
                    
                    if is_online:
                        online += 1
                    
                    checked += 1
                    
                    # تاخیر بین چک‌ها
                    import time
                    time.sleep(0.5)
                    
        except Exception as e:
            continue
    
    # ذخیره تغییرات
    db._write_json(db.configs_file, configs_data)
    
    text = f"""
    ✅ **بروزرسانی کامل شد**
    
    📊 نتایج:
    • کل کانفیگ‌ها: {total_configs}
    • بررسی شده: {checked}
    • آنلاین: {online}
    • آفلاین: {checked - online}
    
    ⏰ زمان: {datetime.now().strftime('%H:%M:%S')}
    """
    
    keyboard = [
        [InlineKeyboardButton("🔙 بازگشت", callback_data="admin_panel")]
    ]
    
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

# تابع برای ریست آمار روزانه
async def reset_daily_stats_job(context: ContextTypes.DEFAULT_TYPE):
    """ریست آمار روزانه کاربران"""
    print("در حال ریست آمار روزانه...")
    
    users_data = db._read_json(db.users_file)
    
    for user_id, user_data in users_data.items():
        user_data["daily_upload"] = 0
        user_data["daily_download"] = 0
    
    db._write_json(db.users_file, users_data)
    print("آمار روزانه ریست شد.")

# رجیستر کردن هندلرهای ادمین
def register_admin_handlers(application):
    """ثبت تمام هندلرهای ادمین"""
    # پنل مدیریت
    application.add_handler(CallbackQueryHandler(admin_panel, pattern="^admin_panel$"))
    
    # آمار مدیریت
    application.add_handler(CallbackQueryHandler(admin_stats_handler, pattern="^admin_stats$"))
    
    # مدیریت کاربران
    application.add_handler(CallbackQueryHandler(admin_users_handler, pattern="^admin_users$"))
    application.add_handler(CallbackQueryHandler(admin_search_user_handler, pattern="^admin_search_user$"))
    application.add_handler(CallbackQueryHandler(admin_add_vip_handler, pattern="^admin_add_vip_"))
    application.add_handler(CallbackQueryHandler(admin_add_vip_days_handler, pattern="^vip_days_"))
    application.add_handler(CallbackQueryHandler(admin_remove_vip_handler, pattern="^admin_remove_vip_"))
    
    # مدیریت کانفیگ‌ها
    application.add_handler(CallbackQueryHandler(admin_configs_handler, pattern="^admin_configs$"))
    application.add_handler(CallbackQueryHandler(admin_delete_offline_handler, pattern="^admin_delete_offline$"))
    
    # سایر
    application.add_handler(CallbackQueryHandler(admin_export_handler, pattern="^admin_export$"))
    application.add_handler(CallbackQueryHandler(admin_manual_check_handler, pattern="^admin_manual_check$"))
    
    # هندلر دریافت پیام برای جستجوی کاربر
    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND, 
        handle_user_search
    ))