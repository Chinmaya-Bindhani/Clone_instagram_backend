import os
import tempfile
from .services.posts import publish_if_ready
from celery import shared_task
from PIL import Image, ImageOps, UnidentifiedImageError

from . import storage
from .models import Media

Image.MAX_IMAGE_PIXELS = 50_000_000      # protects against decompression bombs
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
SIZES = {"thumb": 320, "medium": 1080}


class InvalidMedia(Exception):
    pass


def _mark_failed(media_id):
    Media.objects.filter(id=media_id).update(status=Media.Status.FAILED)


@shared_task(bind=True, max_retries=3, retry_backoff=True)
def process_media(self, media_id):
    # Claim the job atomically, so duplicate deliveries do nothing.
    claimed = Media.objects.filter(
        id=media_id,
        status__in=[Media.Status.UPLOADED, Media.Status.PROCESSING],
    ).update(status=Media.Status.PROCESSING)
    if not claimed:
        return

    media = Media.objects.get(id=media_id)

    if media.kind == Media.Kind.VIDEO:
        # 5b: video processing. Until then, leave the status as is.
        Media.objects.filter(id=media_id).update(status=Media.Status.UPLOADED)
        return

    try:
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            storage.download_raw(media.original_key, src)
            _process_image(media, src, tmp)
    except (InvalidMedia, UnidentifiedImageError, Image.DecompressionBombError):
        _mark_failed(media_id)             # bad file: retrying won't help
        return
    except Exception as exc:               # network/storage errors: retry
        if self.request.retries >= self.max_retries:
            _mark_failed(media_id)
            raise
        raise self.retry(exc=exc)

    media.status = Media.Status.READY
    media.save(update_fields=["status", "width", "height", "variants"])
    post_id = Media.objects.values_list("post_id", flat=True).get(id=media_id)
    if post_id:
        publish_if_ready(post_id)
    media.save()


def _process_image(media, src, tmp):
    img = Image.open(src)
    if img.format not in ALLOWED_FORMATS:
        raise InvalidMedia(f"Unexpected format {img.format}")
    img.load()                                       # a full decode is the real check

    img = ImageOps.exif_transpose(img).convert("RGB")   # fix rotation
    media.width, media.height = img.size

    base = f"processed/{media.owner_id}/{media.id}"
    variants = {}
    for name, size in SIZES.items():
        copy = img.copy()
        copy.thumbnail((size, size))                 # never upscales
        out = os.path.join(tmp, f"{name}.webp")
        copy.save(out, "WEBP", quality=82)           # re-encoding strips EXIF and GPS
        key = f"{base}/{name}.webp"
        storage.upload_media(out, key, "image/webp")
        variants[name] = key
    media.variants = variants