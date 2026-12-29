from rest_framework import serializers
from . import storage
from .models import Media, Post,Comment

class UploadInitSerializer(serializers.Serializer):

    content_type = serializers.CharField()
    size = serializers.IntegerField(min_value=1)

class PostCreateserializer(serializers.Serializer):
    caption  = serializers.CharField(max_length = 2200 , allow_blank=True,required=False, default="")
    media_ids = serializers.ListField(
        child = serializers.UUIDField(),min_length=1,max_length =10
    )

    def validate_media_ids(self, value):
        if len(value) != len(set(value)):
            raise serializers.ValidationError("duplicate media ids ")
        return value

class MediaSerializer(serializers.ModelSerializer):
    urls = serializers.SerializerMethodField()

    class Meta:
        model = Media
        fields = ["id","kind","width","height","duration_sec","urls"]

    def get_urls(self, obj):
        return {name: storage.public_url(key) for name, key in obj.variants.items()}

class PostSerializer(serializers.ModelSerializer):
    author = serializers.SerializerMethodField()
    media = MediaSerializer(many=True, read_only=True)
    is_liked = serializers.BooleanField(read_only=True)

    class Meta:
        model = Post
        fields = ["id", "author", "caption", "status", "media",
                  "like_count", "comment_count", "is_liked", "created_at"]

    def get_author(self, obj):
        return {"id": obj.author_id, "username": obj.author.get_username()}

class CommentCreateSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=1000)
    parent_id = serializers.IntegerField(required=False,allow_null=True)

class CommentSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()
    reply_to = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ["id", "user", "text", "parent_id", "reply_to",
                  "reply_count", "created_at"]

    def get_user(self, obj):
        return {"id": obj.user_id, "username": obj.user.get_username()}

    def get_reply_to(self, obj):
        return obj.reply_to_user.get_username() if obj.reply_to_user else None