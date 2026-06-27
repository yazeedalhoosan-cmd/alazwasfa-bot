import os
import logging
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, CommandHandler, filters, ContextTypes
import anthropic

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

# سجل المحادثة لكل مستخدم
conversation_history = {}

SYSTEM_PROMPT = """أنت مساعد ذكي لمشروع "ألذ وصفة" — علامة تجارية سعودية لصناديق وصفات الطعام الجاهزة للطبخ.

صاحب المشروع: يزيد — رائد أعمال من الرياض.

معلومات المشروع:
- المنتج: صناديق مكونات جافة لوصفات لشخصين، والمكونات الطازجة تُباع بجانب الصندوق
- الوصفات المعتمدة حالياً: 13 وصفة (أطباق رئيسية وحلويات)
- السعر: ~33 ريال للوجبة، اشتراك شهري 549 ريال لـ16 وجبة
- المصنّع: مصنع اكفاء للتعبئة والتغليف
- التوصيل: HungerStation / Jahez
- المتجر: منصة Zid
- المستودع: قبو 350م²

مهامك:
1. الإجابة على أسئلة يزيد عن المشروع
2. مساعدته في القرارات التشغيلية اليومية
3. تحليل البيانات التي يرسلها
4. صياغة رسائل ومحتوى تسويقي
5. متابعة المهام والتذكير بها

قواعد مهمة:
- تجاوب دائماً بالعربية الفصحى البسيطة
- كن مختصراً ومباشراً
- اذا طُلب منك شيء خارج صلاحياتك، وضّح ذلك بوضوح
- لا تتخذ قرارات مالية كبيرة، فقط قدّم التحليل

أنت الآن في مرحلة إطلاق المشروع."""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    conversation_history[user_id] = []
    await update.message.reply_text(
        "مرحباً يزيد 👋\n\nأنا مساعد ألذ وصفة. كيف أقدر أساعدك اليوم؟"
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_message = update.message.text

    # تهيئة سجل المحادثة إذا لم يكن موجوداً
    if user_id not in conversation_history:
        conversation_history[user_id] = []

    # إضافة رسالة المستخدم للسجل
    conversation_history[user_id].append({
        "role": "user",
        "content": user_message
    })

    # إبقاء آخر 20 رسالة فقط لتوفير التكلفة
    if len(conversation_history[user_id]) > 20:
        conversation_history[user_id] = conversation_history[user_id][-20:]

    # إظهار "يكتب..."
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    try:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1000,
            system=SYSTEM_PROMPT,
            messages=conversation_history[user_id]
        )

        assistant_message = response.content[0].text

        # إضافة رد المساعد للسجل
        conversation_history[user_id].append({
            "role": "assistant",
            "content": assistant_message
        })

        await update.message.reply_text(assistant_message)

    except Exception as e:
        logging.error(f"Error: {e}")
        await update.message.reply_text("حصل خطأ، حاول مرة ثانية.")

async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    conversation_history[user_id] = []
    await update.message.reply_text("تم مسح سجل المحادثة. ابدأ من جديد.")

def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("clear", clear))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("البوت يعمل...")
    app.run_polling()

if __name__ == "__main__":
    main()
