from django.db import models


class SearchModel(models.Model):
    search_hash = models.CharField(max_length=255, unique=True)
    query = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)


class VideoResult(models.Model):
    search = models.ForeignKey(
        SearchModel,
        on_delete=models.CASCADE,
        related_name="videos"
    )

    video_id = models.CharField(max_length=50)
    title = models.CharField(max_length=500)
    video_url = models.URLField()
    thumbnail_url = models.URLField(null=True, blank=True)

    channel_id = models.CharField(max_length=100)
    channel_username = models.CharField(max_length=255, null=True, blank=True)

    view_count_text = models.CharField(max_length=100, null=True, blank=True)
    publish_date = models.CharField(max_length=100, null=True, blank=True)
    duration = models.CharField(max_length=50, null=True, blank=True)

    rank = models.IntegerField()

    created_at = models.DateTimeField(auto_now_add=True)
