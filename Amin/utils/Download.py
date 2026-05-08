import os
from typing import Any, cast
from yt_dlp import YoutubeDL


class YouTubeDownloader:

    def __init__(
        self,
        output_dir="videos",
        cookies_dir="cookies",
        cookies_file="www.youtube.com_cookies.txt",
        browser=None,                     # default: do NOT fallback to chrome
        use_js_solver=True,
        ffmpeg_path=None
    ):
        self.output_dir = output_dir
        self.cookies_dir = cookies_dir
        self.cookies_file = cookies_file
        self.browser = browser
        self.use_js_solver = use_js_solver
        self.ffmpeg_path = ffmpeg_path

        self._prepare_folders()

    # -------------------------------------------------

    def _prepare_folders(self):
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.cookies_dir, exist_ok=True)

        # Construct full cookies file path
        if self.cookies_file:
            self.cookies_file = os.path.join(self.cookies_dir, self.cookies_file)

    # -------------------------------------------------

    def _progress_hook(self, d):
        if d["status"] == "downloading":
            percent = d.get("_percent_str", "").strip()
            speed = d.get("_speed_str", "")
            eta = d.get("_eta_str", "")
            print(f"{percent} | {speed} | ETA {eta}", end="\r")

        elif d["status"] == "finished":
            print("\nDownload finished. Processing...")

    # -------------------------------------------------

    def _base_options(self):

        opts = {
            "outtmpl": os.path.join(self.output_dir, "%(title)s.%(ext)s"),
            "noplaylist": True,
            "progress_hooks": [self._progress_hook],
            "quiet": False,
        }

        # JS Challenge Solver (REQUIRED for 2024/2025 YouTube)
        if self.use_js_solver:
            opts["js_runtimes"] = {
                "deno": {}
            }
            opts["remote_components"] = [
                "ejs:github"
            ]
            # Force Web client to ensure JS challenge is solvable
            opts["extractor_args"] = {
                "youtube": {
                    "player_client": ["web"]
                }
            }

        # ---- COOKIE HANDLING ----
        if self.cookies_file and os.path.exists(self.cookies_file):
            print(f"Using cookies file: {self.cookies_file}")
            opts["cookiefile"] = self.cookies_file

        elif self.browser:
            # Fallback – use only if user explicitly wants
            print(f"Using browser cookies from: {self.browser}")
            opts["cookiesfrombrowser"] = (self.browser,)

        else:
            print("WARNING: No cookies provided. Some videos WILL fail.")

        # ffmpeg path
        if self.ffmpeg_path:
            opts["ffmpeg_location"] = self.ffmpeg_path

        return opts

    # -------------------------------------------------

    def download_video(self, url, quality="bestvideo+bestaudio/best"):
        opts = self._base_options()
        opts["format"] = quality if quality else "bestvideo+bestaudio/best"

        try:
            with YoutubeDL(cast(Any, opts)) as ydl:
                ydl.download([url])

        except Exception as e:
            print(f"Download failed: {e}")

    # -------------------------------------------------

    def download_audio(self, url, codec="mp3"):

        opts = self._base_options()
        opts.update({
            "format": "bestaudio/best",
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": codec,
                    "preferredquality": "192",
                }
            ],
        })

        try:
            with YoutubeDL(cast(Any, opts)) as ydl:
                ydl.download([url])

        except Exception as e:
            print(f"Audio download failed: {e}")

    # -------------------------------------------------

    def get_video_info(self, url):

        opts = self._base_options()
        opts["quiet"] = True

        try:
            with YoutubeDL(cast(Any, opts)) as ydl:
                info = ydl.extract_info(url, download=False)

            return {
                "title": info.get("title"),
                "uploader": info.get("uploader"),
                "duration": info.get("duration"),
                "views": info.get("view_count"),
                "upload_date": info.get("upload_date"),
            }

        except Exception as e:
            print(f"Info extraction failed: {e}")
            return None


# -------------------------------------------------
# Example Usage
# -------------------------------------------------


if __name__ == "__main__":

    downloader = YouTubeDownloader(
        output_dir="videos",
        cookies_dir="cookies",
        cookies_file="www.youtube.com_cookies.txt",
        browser=None,         # IMPORTANT: do NOT fall back to Chrome
        use_js_solver=True
    )

    url = "https://youtu.be/pp09prOgRAk"

    downloader.download_video(url)

    info = downloader.get_video_info(url)
    # print(info)
