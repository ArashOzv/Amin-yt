from telegram import Update
from telegram.ext import CallbackContext
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from database.queries import db_get_user_by_id, db_register_user



async def start(update:Update, context=CallbackContext) -> None:
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id


    user = db_get_user_by_id(user_id)

    if not user:
        db_register_user(
            username=user_id,
            first_name=update.effective_user.first_name if update.effective_user.first_name else '',
            last_name=update.effective_user.last_name if update.effective_user.last_name else '',
            bale_id=f'@{update.effective_user.username}' if update.effective_user.username else ''
        )

    first_name_text = update.effective_user.first_name if update.effective_user.first_name else 'کاربر'

    greet_text = f'سلام {first_name_text} عزیز، به ربات امین خوش امدید. میتوانید از خدمات ربات استاده کنید'

    keys = [
        [InlineKeyboardButton('سرچ یوتوب', callback_data='YoutubeSearch')]
    ]

    await context.bot.send_message(
        chat_id=chat_id,
        text = greet_text,
        reply_markup = InlineKeyboardMarkup(keys)
    )









