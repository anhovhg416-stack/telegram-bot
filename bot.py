import nest_asyncio

nest_asyncio.apply()

import asyncio
import logging
from telegram import Update, constants
from telegram.ext import (
    ApplicationBuilder,
    ContextTypes,
    CommandHandler,
    MessageHandler,
    filters,
)
from google.genai import Client

# ⚙️ កំណត់តម្លៃផ្ទាល់ខ្លួន (Configuration)
GEMINI_API_KEY = (
    "AQ.Ab8RN6IqFVFsOgtEeyzoHo_v1yrMx2V8L_DUUhhKdSsOi3z3g"
)
TELEGRAM_BOT_TOKEN = (
    "8944212287:AAHbE7H3L8pevVo51egQeoSVn_n0iguqLRU"
)
ADMIN_CHAT_ID = 6768997034
BOT_NAME = "Master AI Controller"

# 🛠️ កំណត់ Logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

# 🚀 ចាប់ផ្តើម Client របស់ Gemini
client = Client(api_key=GEMINI_API_KEY)
chat_histories = {}


# ✂️ មុខងារបំបែកអត្ថបទវែងៗ (Chunking Messages)
def split_text_by_length(text, limit=4000):
    lines = text.split("\n")
    chunks = []
    current_chunk = ""
    for line in lines:
        if len(current_chunk) + len(line) + 1 > limit:
            chunks.append(current_chunk)
            current_chunk = line
        else:
            if current_chunk:
                current_chunk += "\n" + line
            else:
                current_chunk = line
    if current_chunk:
        chunks.append(current_chunk)
    return chunks


# 🏁 ពាក្យបញ្ជា /start
async def start(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    user = update.effective_user
    welcome_msg = (
        f"សួស្តី {user.first_name}!\n"
        f"ខ្ញុំជា {BOT_NAME} ដែលមានប្រើប្រាស់ប្រព័ន្ធ Gemini 2.5 Flash "
        "ជួយឆ្លើយតបអ្នក.\n\n"
        "អ្នកអាចជជែកជាមួយខ្ញុំបានធម្មតា។ ប្រើប្រាស់ /reset "
        "ដើម្បីលុបប្រវត្តិសន្ទនាចាស់ៗ!"
    )
    await update.message.reply_text(welcome_msg)


# 🔄 ពាក្យបញ្ជា /reset
async def reset_chat(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    user_id = update.effective_user.id
    if user_id in chat_histories:
        del chat_histories[user_id]
    await update.message.reply_text(
        "បានលុបប្រវត្តិសន្ទនាចាស់ៗរួចរាល់ហើយ។ តោះចាប់ផ្តើមថ្មី!"
    )


# 💬 មុខងារឆ្លើយតប (Message Handler)
async def handle_message(
    update: Update, context: ContextTypes.DEFAULT_TYPE
):
    user_id = update.effective_user.id
    user_message = update.message.text

    if not user_message:
        return

    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action=constants.ChatAction.TYPING,
    )

    if user_id not in chat_histories:
        chat_histories[user_id] = client.chats.create(
            model="gemini-2.5-flash"
        )
    chat = chat_histories[user_id]

    try:
        response = await asyncio.to_thread(
            chat.send_message, user_message
        )
        bot_reply = response.text

        if len(bot_reply) > 4000:
            chunks = split_text_by_length(bot_reply, limit=4000)
            for chunk in chunks:
                await update.message.reply_text(
                    chunk, parse_mode=constants.ParseMode.MARKDOWN
                )
                await asyncio.sleep(0.5)
        else:
            await update.message.reply_text(
                bot_reply, parse_mode=constants.ParseMode.MARKDOWN
            )

    except Exception as e:
        logging.error(f"Error: {e}")
        await update.message.reply_text(
            "សូមអភ័យទោស មានបញ្ហាបច្ចេកទេសបន្តិច!"
        )


# 🏃 ការដំណើរការ Bot (Main Function)
if __name__ == "__main__":
    application = (
        ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()
    )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("reset", reset_chat))
    application.add_handler(
        MessageHandler(
            filters.TEXT & (~filters.COMMAND), handle_message
        )
    )

    logging.info(f"Starting {BOT_NAME}...")
    application.run_polling()