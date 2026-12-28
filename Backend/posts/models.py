from django.db import models
from django.conf import  settings
from django.db. models import  F ,Q
import uuid

User = settings.AUTH_USER_MODEL

class Post(models.Model):
    class Status(models.TextChoices):
        PROCESSING = "processing"
        PUBLISHED = "published"

    author = models.ForeignKey(User,on_delete=models.CASCADE,related_name="posts")
    caption = models.TextField(max_length=2200, blank=True)
    status = models.CharField(max_length=12, choices= Status.choices,default=Status.PROCESSING)
    created_at = models.DateTimeField(auto_now_add=True)
    like_count = models.PositiveIntegerField(default=0)
    comment_count = models.PositiveIntegerField(default=0)
    class Meta:
        indexes = [
            models.Index(fields=["status","-created_at"]),
            models.Index(fields=["author","-created_at"]),
        ]

class Media(models.Model):
    class Kind(models.TextChoices):
        IMAGE = 'image'
        VIDEO = "video"

    class Status(models.TextChoices):
        PENDING = 'pending'
        UPLOADED = 'uploaded'
        PROCESSING = 'processing'
        READY = 'ready'
        FAILED = 'failed'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4,editable=False)
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    post = models.ForeignKey(Post, null=True, blank=True , on_delete=models.CASCADE,related_name='media')
    position = models.PositiveSmallIntegerField(default=0)
    kind = models.CharField(max_length=5, choices=Kind.choices)
    status = models.CharField(max_length=12, choices=Status.choices,default=Status.PENDING)
    content_type = models.CharField(max_length=100)
    original_key = models.CharField(max_length=500)
    variants = models.JSONField(default=dict)
    declared_size = models.PositiveBigIntegerField(default=0)
    size_bytes = models.PositiveBigIntegerField(null=True)
    width = models.PositiveIntegerField(null=True)
    height = models.PositiveIntegerField(null=True)
    duration_sec = models.FloatField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)


    class Meta:
        ordering = ["position"]

class Like(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="likes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "post"], name="uniq_like")]

class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    parent = models.ForeignKey("self", null=True, blank=True,on_delete=models.CASCADE, related_name="replies")
    reply_to_user = models.ForeignKey(User, null=True, blank=True,on_delete=models.SET_NULL, related_name="+")
    text = models.TextField(max_length=1000)
    reply_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["post", "parent", "created_at"]),
        ]