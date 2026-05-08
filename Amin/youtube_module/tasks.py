import hashlib
import uuid as UUID

from celery import shared_task, uuid
from pathlib import Path
import os

from utils.Storage import S3StorageService
from utils.Download import YouTubeDownloader
from youtube_module.models import VideoResult
import logging

from celery import shared_task
from .models import SearchModel, VideoResult
from utils.Search import create_client_from_env, SearchInput


logger = logging.getLogger(__name__)

@shared_task
def download_and_upload_video(video_id: int, user_id: str):

    try:
        video = VideoResult.objects.get(id=video_id)
    except VideoResult.DoesNotExist:
        return {"error": "Video not found"}

    # Prepare folder
    download_dir = Path("downloaded_videos") / str(user_id)
    download_dir.mkdir(parents=True, exist_ok=True)

    # Download video
    downloader = YouTubeDownloader(
        output_dir=download_dir,
        cookies_dir="cookies",
        cookies_file="www.youtube.com_cookies.txt",
        browser=None,         # IMPORTANT: do NOT fall back to Chrome
        use_js_solver=True
    )

    logger.info(f"Starting download for video: {video.video_url}")

    downloader.download_video(video.video_url)

    # Find latest downloaded file
    files = list(download_dir.glob("*"))
    if not files:
        return {"error": "Download failed"}

    file_path = max(files, key=lambda f: f.stat().st_mtime)

    # Upload to S3
    s3 = S3StorageService()
    file_url = s3.upload_file(
        file_path=str(file_path),
        user_id=user_id,
        object_name=file_path.name
    )

    os.remove(file_path)

    return {"success": True, "url": file_url}





@shared_task(bind=True)
def run_youtube_search(self, auth_hash, search_query):

    search_client = create_client_from_env()

    search_input = SearchInput(
        search_queries=[search_query],
        type="Video",
        max_page=1,
        country="US"
    )

    api_results = search_client.search(search_input)

    search_hash = f"{str(UUID.uuid4())}_{search_query}"
    
    search = SearchModel.objects.create(
        search_hash=search_hash,
        query=search_query
    )

    videos_to_create = []

    for item in api_results:
        videos_to_create.append(
            VideoResult(
                search=search,
                video_id=item["video_id"],
                title=item["title"],
                video_url=item["video_url"],
                thumbnail_url=item.get("thumbnail_url"),
                channel_id=item["channel_id"],
                channel_username=item["channel_username"],
                view_count_text=item.get("view_count_text"),
                publish_date=item.get("publish_date"),
                duration=item.get("video_duration"),
                rank=item["rank"],
            )
        )

    VideoResult.objects.bulk_create(videos_to_create)

    return {
        "search_hash": search_hash,
        "videos_saved": len(videos_to_create)
    }

