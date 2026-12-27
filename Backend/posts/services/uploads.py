import uuid
from django.conf import settings
from rest_framework.exceptions import  ValidationError
from .. import storage
from ..models import  Media
from ..tasks import process_media
from django.db import  transaction
MB = 1024 *1024

# SUPPORTED CONTENT_TYPES FOR INSTAGRAM
ALLOWED = {
    "image/jpeg":      ("image", "jpg", 15 * MB),
    "image/png":       ("image", "png", 15 * MB),
    "image/webp":      ("image", "webp", 15 * MB),
    "video/mp4":       ("video", "mp4", 500 * MB),
    "video/quicktime": ("video", "mov", 500 * MB),
}

def init_uploader(user,content_type,size):
    if content_type not in ALLOWED:
        raise  ValidationError({"content_type":"Unsupported file type "})
    kind , ext, max_bytes = ALLOWED[content_type]
    if size > max_bytes:
        raise ValidationError({"size": f"Too large (max {max_bytes // MB} MB)."})

    media_id = uuid.uuid4()
    key = f"raw/{user.id}/{media_id}.{ext}"  # never use the user's filename
    media = Media.objects.create(
        id=media_id, owner=user, kind=kind, content_type=content_type,
        original_key=key, declared_size=size,
    )
    url = storage.presign_put(key, content_type, size)
    return media, url


def complete_upload(media):
    meta = storage.head_raw(media.original_key)
    if meta is None:
        raise ValidationError("file not found / Try again")

    real_size = meta["ContentLength"]
    _,_, max_bytes = ALLOWED[media.content_type]

    if real_size != media.declared_size or real_size > max_bytes:
        storage.delete_raw(media.original_key)
        media.status = Media.Status.FAILED
        media.save(update_fields=["status"])
        raise ValidationError("file size is more than expected")

    media.size_bytes = real_size
    media.status = Media.Status.UPLOADED
    media.save(update_fields=["size_bytes","status"])
    transaction.on_commit(lambda: process_media.delay(str(media.id)))
    return media

























