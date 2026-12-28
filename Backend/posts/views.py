from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from . models import Media
from .serializers import UploadInitSerializer
from .services import  uploads
from rest_framework.throttling import  ScopedRateThrottle
from django.db.models import Exists,OuterRef,Prefetch, Q
from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from rest_framework.pagination import CursorPagination
from .models import Like,Post
from .serializers import PostCreateserializer,PostSerializer
from .services import posts as post_services
#=========================================================

class UploadInitView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = "login"
    throttle_classes = [ScopedRateThrottle]

    def post(self,request):
        s = UploadInitSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        media, url = uploads.init_uploader(
            request.user, s.validated_data["content_type"], s.validated_data["size"]
        )
        return Response({
            "media_id": media.id,
            "upload_url": url,
            "method": "PUT",
            "headers": {"Content-Type": media.content_type},
        }, status=201)

class UploadCompleteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, media_id):
        media = get_object_or_404(
            Media, id=media_id, owner=request.user, status=Media.Status.PENDING
        )
        uploads.complete_upload(media)
        return Response({"media_id": media.id, "status": media.status}, status=202)


class FeedPagination(CursorPagination):
    ordering ="-created_at"
    page_size =10

def base_queryset(user):
    return (
        Post.objects.select_related("author")
        .prefetch_related(Prefetch(
            "media",
            queryset=Media.objects.filter(status=Media.Status.READY).order_by("position"),
        ))
        .annotate(is_liked=Exists(Like.objects.filter(post=OuterRef("pk"), user=user)))
    )

class PostListCreateView(generics.ListCreateAPIView):
    serializer_class = PostSerializer
    pagination_class = FeedPagination

    def get_queryset(self):
        return base_queryset(self.request.user).filter(status=Post.Status.PUBLISHED)

    def create(self,request, *args, **kwargs):
        s = PostCreateserializer(data = request.data)
        s.is_valid(raise_exception=True)
        post = post_services.create_post(
            request.user, s.validated_data["caption"], s.validated_data["media_ids"]
        )
        return Response({"id": post.id, "status": post.status}, status=201)

class PostDetailView(generics.RetrieveDestroyAPIView):
    serializer_class = PostSerializer

    def get_queryset(self):
        user = self.request.user
        return base_queryset(user).filter(Q(status=Post.Status.PUBLISHED) | Q(author=user))

    def perform_destroy(self, instance):
        if instance.author_id != self.request.user.id:
            raise PermissionDenied(" this post isnt yours ")
        instance.delete()
        