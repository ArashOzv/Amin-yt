from telegram.ext import ConversationHandler, CallbackQueryHandler, MessageHandler, CallbackContext
from telegram import Update
from telegram.ext import filters


from handlers.essensial_handlers import start

from handlers.youtube_handlers import initiate_youtube_search, search_youtube
from handlers.youtube_handlers import GetYoutubeSearchQuery, SearchYoutube



async def Cancel(update: Update, context: CallbackContext) -> int:
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    query = update.callback_query

    await query.delete_message()

    context.user_data.clear() if context.user_data else None
    await start(update, context)

    return ConversationHandler.END



youtube_search_conv_handler = ConversationHandler(
    entry_points=[CallbackQueryHandler(initiate_youtube_search, pattern='YoutubeSearch')],
    states={
        GetYoutubeSearchQuery: [CallbackQueryHandler(initiate_youtube_search, pattern='YoutubeSearch')],
        SearchYoutube: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, search_youtube)
        ],
        
    },
    fallbacks=[
        CallbackQueryHandler(Cancel, pattern='Cancel'),
    ],
    allow_reentry=True
)

