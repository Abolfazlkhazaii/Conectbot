from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from datetime import datetime
from utils.database import Database
from config import ADMIN_IDS, XP_UPLOAD, XP_INVITE

db = Database()

async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """نمایش پروفایل کاربر"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    user = db.get_user(user_id)
    
    # محاسبه روزهای باقیمانده ویژه
    vip_days_left = 0
    if user.get("vip_until"):
        vip_until = datetime.fromisoformat(user["vip_until"])
        now = datetime.now()
        if vip_until > now:
            vip_days_left = (vip_until - now).days
    
    # ایجاد متن پروفایل
    status_emoji = "💎" if user["status"] == "vip" else "👤"
    status_text = "کاربر ویژه" if user["status"] == "vip" else "کاربر عادی"
    
    profile_text = f"""
    {status_emoji} **پروفایل کاربر**
    
    👤 شناسه: `{user_id}`
    🎖️ وضعیت: {status_text}
    ⭐ امتیاز: {user['xp']} XP
    
    📊 آمار فعالیت:
    • کل آپلودها: {user['upload_count']}
    • کل دانلودها: {user['download_count']}
    • دعوت‌ها: {user['invites']} کاربر
    • تاریخ عضویت: {user['join_date'][:10]}
    
    🔄 محدودیت‌های امروز:
    • آپلود: {user['daily_upload']}/5
    • دانلود: {user['daily_download']}/{10 if user['status'] == 'vip' else 3}
    """
    
    # افزودن اطلاعات ویژه
    if user["status"] == "vip":
        profile_text += f"\n💎 **اشتراک ویژه:** {vip_days_left} روز باقی مانده"
    
    # افزودن پیشرفت به ویژه
    xp_needed = max(0, 500 - user['xp'])
    invites_needed = max(0, 3 - user['invites'])
    
    if user["status"] != "vip":
        profile_text += f"""
        
    🎯 **پیشرفت به ویژه:**
    • {xp_needed} امتیاز دیگر برای ۷ روز ویژه
    • {invites_needed} دعوت دیگر برای ۱۴ روز ویژه
        """
    
    # ایجاد دکمه‌ها
    keyboard = []
    
    # دکمه‌های عمومی
    keyboard.append([InlineKeyboardButton("📤 کانفیگ‌های من", callback_data="my_configs")])
    keyboard.append([InlineKeyboardButton("📊 آمار کانفیگ‌ها", callback_data="config_stats")])
    
    # دکمه‌های ویژه‌سازی
    if user["status"] != "vip":
        keyboard.append([
            InlineKeyboardButton("💎 ارتقاء به ویژه", callback_data="upgrade_vip"),
            InlineKeyboardButton("👥 دعوت دوستان", callback_data="invite_friends")
        ])
    
    # دکمه‌های مدیریتی برای ادمین
    if user_id in ADMIN_IDS:
        keyboard.append([InlineKeyboardButton("👑 پنل مدیریت", callback_data="admin_panel")])
    
    keyboard.append([InlineKeyboardButton("🏠 صفحه اصلی", callback_data="back_to_main")])
    
    await query.message.edit_text(
        profile_text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def my_configs_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """نمایش کانفیگ‌های کاربر"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    user = db.get_user(user_id)
    
    # دریافت همه کانفیگ‌ها از دیتابیس
    configs_data = db._read_json(db.configs_file)
    
    # فیلتر کانفیگ‌های کاربر
    user_configs = []
    total_downloads = 0
    total_rating = 0
    
    for config_id, config in configs_data.items():
        if config.get("user_id") == user_id:
            user_configs.append(config)
            total_downloads += config.get("download_count", 0)
            total_rating += config.get("rating", 0)
    
    if not user_configs:
        text = """
        📭 **کانفیگ‌های شما**
        
        شما هنوز کانفیگی ارسال نکرده‌اید.
        
        با ارسال کانفیگ می‌توانید:
        • امتیاز دریافت کنید
        • کانفیگ‌های دیگران را ببینید
        • در سیستم امتیازدهی شرکت کنید
        """
        
        keyboard = [
            [InlineKeyboardButton("📤 ارسال اولین کانفیگ", callback_data="upload_menu")],
            [InlineKeyboardButton("🔙 بازگشت", callback_data="profile")]
        ]
    else:
        # مرتب‌سازی بر اساس محبوبیت
        user_configs.sort(key=lambda x: x.get("download_count", 0), reverse=True)
        
        configs_list = ""
        for i, config in enumerate(user_configs[:10], 1):  # فقط ۱۰ تا اول
            emoji = "🟢" if config.get("online") else "🔴"
            downloads = config.get("download_count", 0)
            rating = config.get("rating", 0)
            votes = config.get("votes", 0)
            avg_rating = rating / votes if votes > 0 else 0
            
            configs_list += f"{i}. {emoji} {config.get('display_name', 'کانفیگ')}\n"
            configs_list += f"   ⬇️ {downloads} دانلود | ⭐ {avg_rating:.1f}/5 ({votes} رای)\n"
            configs_list += f"   🆔 `{config.get('id', '')}`\n\n"
        
        text = f"""
        📊 **آمار کانفیگ‌های شما**
        
        📈 مجموع آمار:
        • تعداد کانفیگ‌ها: {len(user_configs)}
        • کل دانلودها: {total_downloads}
        • میانگین امتیاز: {(total_rating/len(user_configs)):.1f}/5
        
        🔝 کانفیگ‌های برتر شما:
        {configs_list}
        
        🎯 **توصیه:** کانفیگ‌هایی با امتیاز بالاتر و وضعیت آنلاین، دانلود بیشتری دارند.
        """
        
        keyboard = [
            [InlineKeyboardButton("🔄 به‌روزرسانی وضعیت", callback_data="refresh_configs")],
            [InlineKeyboardButton("📤 ارسال کانفیگ جدید", callback_data="upload_menu")],
            [InlineKeyboardButton("🔙 بازگشت", callback_data="profile")]
        ]
    
    await query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def config_stats_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """آمار کلی کانفیگ‌ها"""
    query = update.callback_query
    await query.answer()
    
    # خواندن داده‌ها
    configs_data = db._read_json(db.configs_file)
    users_data = db._read_json(db.users_file)
    
    # محاسبات
    total_configs = len(configs_data)
    active_configs = sum(1 for c in configs_data.values() if c.get("online"))
    total_downloads = sum(c.get("download_count", 0) for c in configs_data.values())
    top_countries = {}
    
    for config in configs_data.values():
        country = config.get("country", "نامشخص")
        top_countries[country] = top_countries.get(country, 0) + 1
    
    # مرتب‌سازی کشورها
    sorted_countries = sorted(top_countries.items(), key=lambda x: x[1], reverse=True)[:5]
    
    # ایجاد متن
    countries_text = "\n".join([f"• {country}: {count}" for country, count in sorted_countries])
    
    text = f"""
    📈 **آمار کلی سیستم**
    
    👥 کاربران: {len(users_data)}
    📁 کانفیگ‌ها: {total_configs}
    🟢 کانفیگ‌های فعال: {active_configs}
    ⬇️ کل دانلودها: {total_downloads}
    
    🌍 **توزیع کشورها:**
    {countries_text}
    
    ⏰ **آخرین بروزرسانی:** {datetime.now().strftime("%Y-%m-%d %H:%M")}
    """
    
    keyboard = [
        [InlineKeyboardButton("🔝 کانفیگ‌های برتر", callback_data="top_configs")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="profile")]
    ]
    
    await query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def upgrade_vip_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """صفحه ارتقاء به ویژه"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    user = db.get_user(user_id)
    
    text = f"""
    💎 **ارتقاء به کاربر ویژه**
    
    با کاربر ویژه شدن از امکانات زیر بهره‌مند شوید:
    
    ✅ **مزایا:**
    • دانلود نامحدود (۱۰+ در روز)
    • فیلتر بر اساس کشور
    • کانفیگ‌های اختصاصی
    • اولویت در نمایش
    • حذف تبلیغات
    
    💰 **روش‌های ارتقاء:**
    
    1. **امتیازی:** 
       • ۵۰۰ امتیاز = ۷ روز ویژه
       • امتیاز فعلی شما: {user['xp']}
    
    2. **دعوت:**
       • دعوت ۳ کاربر فعال = ۱۴ روز ویژه
       • دعوت‌های شما: {user['invites']}/۳
    
    3. **خرید مستقیم:**
       • ۱ ماه: ۲۰,۰۰۰ تومان
       • ۳ ماه: ۵۰,۰۰۰ تومان
       • ۶ ماه: ۹۰,۰۰۰ تومان
    
    📞 **برای خرید:** با ادمین تماس بگیرید.
    """
    
    keyboard = [
        [
            InlineKeyboardButton("🎯 تبدیل با امتیاز", callback_data="convert_xp"),
            InlineKeyboardButton("👥 تبدیل با دعوت", callback_data="convert_invite")
        ],
        [InlineKeyboardButton("📞 تماس با ادمین", url="https://t.me/your_admin")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="profile")]
    ]
    
    await query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def invite_friends_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """دعوت دوستان"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    user = db.get_user(user_id)
    
    # تولید لینک دعوت
    invite_link = f"https://t.me/{context.bot.username}?start=invite_{user_id}"
    
    text = f"""
    👥 **دعوت از دوستان**
    
    با دعوت هر دوست:
    • ۱۵ امتیاز دریافت می‌کنید
    • به ۳ دعوت برای ۱۴ روز ویژه نزدیک‌تر می‌شوید
    • دوست شما ۱۰ امتیاز هدیه می‌گیرد
    
    📊 آمار دعوت شما:
    • دعوت‌های موفق: {user['invites']}
    • نیاز به ۳ دعوت برای ویژه
    
    🔗 **لینک دعوت شما:**
    `{invite_link}`
    
    📝 **راهنمایی:**
    ۱. این لینک را برای دوستان خود بفرستید
    ۲. دوستان باید با این لینک ربات را شروع کنند
    ۳. پس از اولین آپلود یا دانلود، دعوت ثبت می‌شود
    """
    
    keyboard = [
        [InlineKeyboardButton("📋 کپی لینک", callback_data="copy_invite")],
        [InlineKeyboardButton("🔗 اشتراک‌گذاری", switch_inline_query=f"ربات کانفیگ رایگان! لینک: {invite_link}")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="profile")]
    ]
    
    await query.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def copy_invite_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """کپی لینک دعوت"""
    query = update.callback_query
    await query.answer("لینک در کلیپ‌بورد کپی شد! 📋", show_alert=True)

# هندلر برای بازگشت
async def back_to_profile_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """بازگشت به پروفایل"""
    await profile_command(update, context)