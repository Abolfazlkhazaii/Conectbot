import logging
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ConversationHandler, MessageHandler, filters
from config import BOT_TOKEN
from utils.database import Database
from handlers.start import start_command, button_handler
from handlers.upload import UploadHandler, UPLOAD_TYPE, UPLOAD_FILE, UPLOAD_LINK
from handlers.download import DownloadHandler
from handlers.profile import profile_command
from handlers.admin import admin_panel

# تنظیمات لاگ
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def main():
    """تابع اصلی اجرای ربات"""
    
    # ایجاد اپلیکیشن
    application = Application.builder().token(BOT_TOKEN).build()
    
    # ایجاد دیتابیس
    db = Database()
    
    # ایجاد هندلرها
    upload_handler = UploadHandler(db)
    download_handler = DownloadHandler(db)
    
    # دستور /start
    application.add_handler(CommandHandler("start", start_command))
    
    # هندلر دکمه‌ها
    application.add_handler(CallbackQueryHandler(button_handler))
    
    # هندلر آپلود (Conversation)
    upload_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(upload_handler.start_upload, pattern="^(upload_config|upload_proxy)$")
        ],
        states={
            UPLOAD_TYPE: [
                CallbackQueryHandler(upload_handler.choose_method, pattern="^(method_file|method_link)$"),
                CallbackQueryHandler(button_handler, pattern="^upload_menu$")
            ],
            UPLOAD_FILE: [
                MessageHandler(filters.Document.ALL, upload_handler.handle_file)
            ],
            UPLOAD_LINK: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, upload_handler.handle_link)
            ]
        },
        fallbacks=[
            CommandHandler("cancel", upload_handler.cancel),
            CallbackQueryHandler(button_handler, pattern="^back_to_main$")
        ]
    )
    application.add_handler(upload_conv)
    
    # هندلر دانلود
    application.add_handler(CallbackQueryHandler(
        download_handler.handle_download_config, pattern="^download_config$"
    ))
    application.add_handler(CallbackQueryHandler(
        download_handler.send_config_file, pattern="^download_"
    ))
    # ثبت هندلرهای پروفایل
application.add_handler(CallbackQueryHandler(my_configs_handler, pattern="^my_configs$"))
application.add_handler(CallbackQueryHandler(config_stats_handler, pattern="^config_stats$"))
application.add_handler(CallbackQueryHandler(upgrade_vip_handler, pattern="^upgrade_vip$"))
application.add_handler(CallbackQueryHandler(invite_friends_handler, pattern="^invite_friends$"))
application.add_handler(CallbackQueryHandler(copy_invite_handler, pattern="^copy_invite$"))
application.add_handler(CallbackQueryHandler(back_to_profile_handler, pattern="^back_to_profile$"))

# ثبت هندلرهای ادمین
from handlers.admin import register_admin_handlers
register_admin_handlers(application)

# افزودن Job برای ریست آمار روزانه (هر روز نیمه شب)
from handlers.admin import reset_daily_stats_job
from telegram.ext import JobQueue

# اگر JobQueue پشتیبانی می‌شود
if application.job_queue:
    application.job_queue.run_daily(
        reset_daily_stats_job,
        time=datetime.time(hour=0, minute=0, second=0),  # نیمه شب
        days=tuple(range(7)),  # همه روزهای هفته
        name="reset_daily_stats"
    )
    
    # دستور پروفایل
    application.add_handler(CallbackQueryHandler(profile_command, pattern="^profile$"))
    
    # دستورات ادمین
    application.add_handler(CallbackQueryHandler(admin_panel, pattern="^admin_panel$"))
    
    # اجرای ربات
    logger.info("ربات در حال اجراست...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
    
