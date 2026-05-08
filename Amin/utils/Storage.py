import os
import time
import logging
import threading
from typing import Optional

import boto3
from boto3.s3.transfer import TransferConfig
from botocore.exceptions import ClientError
from decouple import config


# =========================
# Constants
# =========================
KB = 1024
MB = 1024 * KB
GB = 1024 * MB

logging.basicConfig(level=logging.INFO)


# =========================
# Console Progress Tracker
# =========================
class ProgressPercentage:
    def __init__(self, file_path: str):
        self._file_path = file_path
        self._size = float(os.path.getsize(file_path))
        self._seen_so_far = 0
        self._lock = threading.Lock()

    def __call__(self, bytes_amount):
        with self._lock:
            self._seen_so_far += bytes_amount
            percentage = (self._seen_so_far / self._size) * 100
            print(
                f"Uploading {self._file_path}: "
                f"{self._seen_so_far:.0f}/{self._size:.0f} bytes "
                f"({percentage:.2f}%)"
            )


# =========================
# Telegram Progress Tracker
# =========================
class TelegramProgress:
    def __init__(self, bot, chat_id: int, message_id: int, file_path: str):
        self.bot = bot
        self.chat_id = chat_id
        self.message_id = message_id
        self.file_path = file_path

        self.file_size = float(os.path.getsize(file_path))
        self.uploaded = 0
        self.last_update = 0
        self.lock = threading.Lock()

    def __call__(self, bytes_amount):
        with self.lock:
            self.uploaded += bytes_amount
            now = time.time()

            # prevent too many Telegram edits
            if now - self.last_update < 1:
                return

            self.last_update = now
            percent = (self.uploaded / self.file_size) * 100

            progress_bar = self._build_progress_bar(percent)

            text = (
                f"📤 Uploading file...\n"
                f"{progress_bar} {percent:.1f}%\n"
                f"📦 {self._format_size(self.uploaded)} / {self._format_size(self.file_size)}"
            )

            try:
                self.bot.edit_message_text(
                    chat_id=self.chat_id,
                    message_id=self.message_id,
                    text=text,
                )
            except Exception as e:
                logging.warning(f"Telegram progress update failed: {e}")

    @staticmethod
    def _build_progress_bar(percent: float, length: int = 10) -> str:
        filled = int(length * percent / 100)
        return "[" + "█" * filled + "░" * (length - filled) + "]"

    @staticmethod
    def _format_size(size: float) -> str:
        if size >= GB:
            return f"{size / GB:.2f} GB"
        if size >= MB:
            return f"{size / MB:.2f} MB"
        if size >= KB:
            return f"{size / KB:.2f} KB"
        return f"{size:.0f} B"


# =========================
# S3 Service
# =========================
class S3StorageService:
    def __init__(self):
        self.endpoint_url = config("ENDPOINT_URL")
        self.aws_access_key = config("AWS_ACCESS_KEY")
        self.aws_secret_key = config("AWS_SECRET_KEY")

        self.s3_client = boto3.client(
            "s3",
            endpoint_url=self.endpoint_url,
            aws_access_key_id=self.aws_access_key,
            aws_secret_access_key=self.aws_secret_key,
        )

    def _ensure_bucket_exists(self, bucket_name: str):
        try:
            self.s3_client.head_bucket(Bucket=bucket_name)
        except ClientError:
            logging.info(f"Bucket '{bucket_name}' not found. Creating...")
            self.s3_client.create_bucket(
                Bucket=bucket_name,
                ACL="public-read",
            )
            logging.info(f"Bucket '{bucket_name}' created successfully.")

    def _build_file_url(self, bucket_name: str, object_name: str) -> str:
        return f"{self.endpoint_url.rstrip('/')}/{bucket_name}/{object_name}"

    def upload_file(
        self,
        file_path: str,
        user_id: str,
        object_name: Optional[str] = None,
        bot=None,
        chat_id: Optional[int] = None,
        message_id: Optional[int] = None,
    ) -> Optional[str]:
        """
        Upload file to S3.
        If bot/chat_id/message_id are passed, upload progress is shown in Telegram.
        Otherwise, progress is printed in console.
        """

        if not os.path.exists(file_path):
            logging.error("File does not exist.")
            return None

        bucket_name = f"user-{user_id}"

        if object_name is None:
            object_name = os.path.basename(file_path)

        try:
            self._ensure_bucket_exists(bucket_name)

            transfer_config = TransferConfig(
                multipart_threshold=100 * MB,
                multipart_chunksize=50 * MB,
                max_concurrency=5,
                use_threads=True,
            )

            # choose callback type
            if bot and chat_id and message_id:
                callback = TelegramProgress(
                    bot=bot,
                    chat_id=chat_id,
                    message_id=message_id,
                    file_path=file_path,
                )
            else:
                callback = ProgressPercentage(file_path)

            self.s3_client.upload_file(
                file_path,
                bucket_name,
                object_name,
                ExtraArgs={"ACL": "public-read"},
                Callback=callback,
                Config=transfer_config,
            )

            # final Telegram update
            if bot and chat_id and message_id:
                try:
                    bot.edit_message_text(
                        chat_id=chat_id,
                        message_id=message_id,
                        text="✅ Upload completed successfully!",
                    )
                except Exception as e:
                    logging.warning(f"Final Telegram update failed: {e}")
            else:
                print("Upload completed ✅")

            return self._build_file_url(bucket_name, object_name)

        except ClientError as e:
            logging.error(f"Upload failed: {e}")

            if bot and chat_id and message_id:
                try:
                    bot.edit_message_text(
                        chat_id=chat_id,
                        message_id=message_id,
                        text="❌ Upload failed.",
                    )
                except Exception:
                    pass

            return None

    def delete_file(self, user_id: str, object_name: str) -> bool:
        bucket_name = f"user-{user_id}"

        try:
            self.s3_client.delete_object(
                Bucket=bucket_name,
                Key=object_name,
            )
            logging.info(f"{object_name} deleted successfully.")
            return True

        except ClientError as e:
            logging.error(f"Delete failed: {e}")
            return False




s3 = S3StorageService()

file_url = s3.upload_file(
    file_path="video.mp4",
    user_id="12345"
)

print("File URL:", file_url)
