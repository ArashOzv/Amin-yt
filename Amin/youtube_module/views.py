from celery.result import AsyncResult

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model

from youtube_module.tasks import download_and_upload_video, run_youtube_search
from user_module.models import CustomUser


from decouple import config

LocalDev = config("LocalDev", cast=bool)


class YouTubeSearchAPIView(APIView):

    def post(self, request):

        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return Response({"error": "Missing Authorization header"}, status=401)

        try:
            user = CustomUser.objects.get(password=auth_header)
        except CustomUser.DoesNotExist:
            return Response({"error": "Invalid Authorization hash"}, status=403)

        search_query = request.data.get("search_query")
        if not search_query:
            return Response({"error": "search_query is required"}, status=400)

        task = run_youtube_search.delay(auth_header, search_query)

        return Response(
            {
                "message": "Search started",
                "task_id": task.id
            },
            status=202
        )
    


class StartDownloadView(APIView):
    def post(self, request):
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return Response(
                {"error": "Missing Authorization header"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        try:
            user = CustomUser.objects.get(password=auth_header)
        except CustomUser.DoesNotExist:
            return Response(
                {"error": "Invalid Authorization hash"},
                status=status.HTTP_403_FORBIDDEN
            )

        video_id = request.data["video_id"]

        task = download_and_upload_video.delay(int(video_id), user.username)

        return Response({"task_id": task.id})



class YouTubeSearchResultAPIView(APIView):

    def get(self, request, task_id):

        result = AsyncResult(task_id)

        if result.state == "PENDING":
            return Response({"status": "pending"})

        if result.state == "STARTED":
            return Response({"status": "processing"})

        if result.state == "FAILURE":
            return Response({
                "status": "failed",
                "error": str(result.result)
            })

        if result.state == "SUCCESS":
            return Response({
                "status": "completed",
                "search_hash": result.result["search_hash"],
                "videos_saved": result.result["videos_saved"]
            })


