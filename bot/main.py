from telegram.ext import CommandHandler, CallbackQueryHandler, MessageHandler
from telegram.ext import ApplicationBuilder, filters

from decouple import config

token = config('Token')


from handlers.essensial_handlers import start


from conversations import youtube_search_conv_handler

from handlers.youtube_handlers import youtube_pagination

def main():
    app = (
        ApplicationBuilder()
        .token(token)
        .base_url("https://tapi.bale.ai/bot")          # Bale API base
        .base_file_url("https://tapi.bale.ai/file/bot") # Bale file API
        .build()
    )

    app.add_handler(CommandHandler('start', start))
    app.add_handler(CallbackQueryHandler(pattern='yt_', callback=youtube_pagination))


    app.add_handler(youtube_search_conv_handler)

    app.run_polling()


if __name__ == "__main__":
    main()




