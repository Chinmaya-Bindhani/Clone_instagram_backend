from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from . models import Media
from .serializers import UploadInitSerializer
from .services import  uploads
from rest_framework.throttling import  ScopedRateThrottle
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