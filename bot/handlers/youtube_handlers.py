import asyncio

import httpx
import requests
from telegram import InputMediaPhoto, Update
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import CallbackContext, ConversationHandler
from datetime import datetime, timedelta


from decouple import config

from database.queries import db_get_user_by_id, db_get_video_results

base_url = config("BaseUrl")


GetYoutubeSearchQuery, SearchYoutube = range(2)

async def initiate_youtube_search(update:Update, context:CallbackContext):
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id


    #check for remaining searches
    remaining_yt_search = 3


    await context.bot.send_message(
        chat_id=chat_id,
        text = f'لطفا عبارت جست و جوی خود را بنویسید تا در یوتوب جست و جو انجام شود\nشما 3 سرچ رایگان در هر روز دارید\nمیزان باقی مانده: {remaining_yt_search}'
    )

    return SearchYoutube




async def search_youtube(update: Update, context: CallbackContext):

    chat_id = update.effective_chat.id
    user_id = update.effective_user.id

    if not update.effective_message.text:
        await context.bot.send_message(
            chat_id=chat_id,
            text="لطفا عبارت سرچ متنی وارد کنید"
        )
        return SearchYoutube

    search_query = update.effective_message.text
    user = db_get_user_by_id(user_id)

    headers = {
        "Authorization": user.password
    }

    data = {
        "search_query": search_query
    }

    await context.bot.send_message(
        chat_id=chat_id,
        text="🔎 در حال جستجو..."
    )

    async with httpx.AsyncClient(timeout=60) as client:

        # Start search task
        response = await client.post(
            f"{base_url}/api/youtube-search/",
            json=data,
            headers=headers
        )

        result_data = response.json()

        if response.status_code != 202:
            await context.bot.send_message(
                chat_id=chat_id,
                text=f"خطا:\n{result_data}"
            )
            return ConversationHandler.END

        task_id = result_data["task_id"]

        # Poll task result
        search_hash = None

        for _ in range(30):  # max ~30 seconds

            status_res = await client.get(
                f"{base_url}/api/youtube-search-result/{task_id}/",
                headers=headers
            )

            status_data = status_res.json()

            if status_data["status"] == "completed":
                search_hash = status_data["search_hash"]
                break

            if status_data["status"] == "failed":
                await context.bot.send_message(
                    chat_id=chat_id,
                    text="❌ خطا در پردازش جستجو"
                )
                return ConversationHandler.END

            await asyncio.sleep(1)

    if not search_hash:
        await context.bot.send_message(
            chat_id=chat_id,
            text="⏳ زمان جستجو به پایان رسید"
        )
        return ConversationHandler.END

    # Fetch stored videos
    videos_list = db_get_video_results(search_hash=search_hash)

    if not videos_list:
        await context.bot.send_message(
            chat_id=chat_id,
            text="ویدیویی یافت نشد"
        )
        return ConversationHandler.END

    # Store session for pagination
    SESSION_DURATION = 600

    context.user_data["youtube_session"] = {
        "videos": videos_list,
        "expires_at": datetime.now() + timedelta(seconds=SESSION_DURATION)
    }

    # Send first video
    await send_video_page(chat_id, context, videos_list, 0)

    return ConversationHandler.END




def build_caption(video, page, total):

    return (
        f"🎬 *{video.title}*\n\n"
        f"👤 *کانال:* {video.channel_username}\n"
        f"👁 *ویو:* {video.view_count_text or 'N/A'}\n"
        f"⏱ *مدت ویدیو:* {video.duration or 'N/A'}\n"
        f"📅 *تاریخ انتشار:* {video.publish_date or 'N/A'}\n\n"
        # f"🔗 [Watch on YouTube]({video.video_url})\n\n"
        f"📄 {page+1}/{total}"
    )



def build_keyboard(page, total, video):
    buttons = []
    pagination_buttons = []

    if page < total - 1:
        pagination_buttons.append(
            InlineKeyboardButton("بعدی ➡️", callback_data=f"yt_{page+1}")
        )
    if page > 0:
        pagination_buttons.append(
            InlineKeyboardButton("⬅️ قبلی", callback_data=f"yt_{page-1}")
        )
    buttons.append(
        InlineKeyboardButton('انتخاب ویدیو', callback_data=f'ProcessVideo_{video.id}')
    )
    return InlineKeyboardMarkup([pagination_buttons, buttons])


async def send_video_page(chat_id, context, videos, page):

    video = videos[page]
    total = len(videos)

    await context.bot.send_photo(
        chat_id=chat_id,
        photo=video.thumbnail_url,
        caption=build_caption(video, page, total),
        parse_mode="Markdown",
        reply_markup=build_keyboard(page, total, video)
    )






async def youtube_pagination(update: Update, context: CallbackContext):

    query = update.callback_query
    await query.answer()

    session = context.user_data.get("youtube_session")

    if not session:
        await query.edit_message_caption("❌ Session expired.")
        return

    # ✅ expiration check
    if datetime.now() > session["expires_at"]:
        context.user_data.pop("youtube_session", None)

        await query.edit_message_caption(
            "⏳ این جلسه منقضی شده است.\nلطفا دوباره جستجو کنید."
        )
        return

    videos = session["videos"]

    page = int(query.data.split("_")[1])
    chat_id = query.message.chat_id
    message_id = query.message.message_id

    await context.bot.delete_message(chat_id, message_id)
    await send_video_page(chat_id, context, videos, page)
