from rest_framework import serializers


class UploadInitSerializer(serializers.Serializer):
    content_type = serializers.CharField()
    size = serializers.IntegerField(min_value=1)