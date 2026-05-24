import os
import sys
import logging
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from PIL import Image
import arabic_reshaper
from bidi.algorithm import get_display

# إعداد السجلات (Logs) لمتابعة حالة البوت على السيرفر
logging.basicConfig(level=logging.INFO)

TOKEN = "8632615034:AAHOekKFzr2swUo3YOhVVkpOrR8zNn9ig64"
# استخدام مجلد مؤقت داخل المجلد الحالي ليعمل على الاستضافة
TEMP_DIR = os.path.join(os.getcwd(), "temp_files")
os.makedirs(TEMP_DIR, exist_ok=True)

def fix_arabic(text):
    return get_display(arabic_reshaper.reshape(text))

async def show_menu_buttons(update: Update):
    keyboard = [
        [KeyboardButton("🖼️ دمج صور إلى PDF"), KeyboardButton("📋 عرض لوحة التحكم")]
    ]
    await update.message.reply_text("📋 لوحة التحكم:", reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True))

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await show_menu_buttons(update)

async def handle_bot_logic(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    chat_id = update.message.chat_id

    if text == "📋 عرض لوحة التحكم":
        context.user_data.clear()
        await show_menu_buttons(update)
    
    elif text == "🖼️ دمج صور إلى PDF":
        context.user_data['mode'] = 'MULTI_IMAGE'
        context.user_data['images'] = []
        await update.message.reply_text("أرسل الصور بالترتيب الذي تريده. عند الانتهاء، اكتب 'تم'.")
    
    elif text and text.lower() == 'تم' and context.user_data.get('mode') == 'MULTI_IMAGE':
        images = context.user_data.get('images', [])
        if not images:
            await update.message.reply_text("لم يتم إرسال أي صور!")
            return
        
        pdf_path = os.path.join(TEMP_DIR, f"final_{chat_id}.pdf")
        c = canvas.Canvas(pdf_path, pagesize=letter)
        for i, img_path in enumerate(images):
            c.drawImage(img_path, 0, 0, width=612, height=792)
            c.setFont("Helvetica", 12)
            c.drawString(300, 20, f"صفحة {i+1}")
            c.showPage()
        c.save()
        
        with open(pdf_path, 'rb') as f:
            await update.message.reply_document(document=f)
        
        # تنظيف الملفات
        for img in images: 
            if os.path.exists(img): os.remove(img)
        if os.path.exists(pdf_path): os.remove(pdf_path)
        context.user_data.clear()

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get('mode') == 'MULTI_IMAGE':
        # اختيار أكبر دقة للصورة
        photo = update.message.photo[-1]
        photo_file = await photo.get_file()
        img_path = os.path.join(TEMP_DIR, f"img_{update.message.chat_id}_{len(context.user_data['images'])}.jpg")
        await photo_file.download_to_drive(img_path)
        context.user_data['images'].append(img_path)
        await update.message.reply_text(f"تمت إضافة الصورة {len(context.user_data['images'])} بنجاح.")

def main():
    # Render يعطي البوت منفذ (Port) خاصاً به
    PORT = int(os.environ.get('PORT', 8080))
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT, handle_bot_logic))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    
    app.run_polling()

if __name__ == '__main__':
    main()
