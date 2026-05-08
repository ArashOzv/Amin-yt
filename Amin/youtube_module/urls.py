from django.urls import path
from .views import YouTubeSearchAPIView, StartDownloadView, YouTubeSearchResultAPIView

urlpatterns = [
    path(
        "youtube-search/",
        YouTubeSearchAPIView.as_view(),
        name="youtube-search"
    ),
    path('download-upload/', StartDownloadView.as_view(), name='download-upload'),
    path("youtube-search-result/<str:task_id>/", YouTubeSearchResultAPIView.as_view()),
]