import json
import os
import subprocess
import tempfile

from celery import shared_task
from PIL import Image, ImageOps, UnidentifiedImageError

from . import storage
from .models import Media
from .services.posts import publish_if_ready

Image.MAX_IMAGE_PIXELS = 50_000_000      # protects against decompression bombs
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
SIZES = {"thumb": 320, "medium": 1080}

MAX_VIDEO_SECONDS = 180
MAX_VIDEO_DIM = 4096
PROBE_TIMEOUT = 30
TRANSCODE_TIMEOUT = 600


class InvalidMedia(Exception):
    """The file is bad. Retrying won't help."""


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

    try:
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src")
            storage.download_raw(media.original_key, src)
            if media.kind == Media.Kind.VIDEO:
                _process_video(media, src, tmp)
            else:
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
    media.save(update_fields=["status", "width", "height", "duration_sec", "variants"])

    # The post may have been attached while we were processing, so re-read it.
    post_id = Media.objects.values_list("post_id", flat=True).get(id=media_id)
    if post_id:
        publish_if_ready(post_id)


def _process_image(media, src, tmp):
    img = Image.open(src)
    if img.format not in ALLOWED_FORMATS:
        raise InvalidMedia(f"Unexpected format {img.format}")
    img.load()                                       # a full decode is the real check

    img = ImageOps.exif_transpose(img).convert("RGB")
    media.width, media.height = img.size

    base = f"processed/{media.owner_id}/{media.id}"
    variants = {}
    for name, size in SIZES.items():
        copy = img.copy()
        copy.thumbnail((size, size))
        out = os.path.join(tmp, f"{name}.webp")
        copy.save(out, "WEBP", quality=82)           # re-encoding strips EXIF and GPS
        key = f"{base}/{name}.webp"
        storage.upload_media(out, key, "image/webp")
        variants[name] = key
    media.variants = variants


def _run(cmd, timeout):
    try:
        return subprocess.run(cmd, check=True, capture_output=True, timeout=timeout)
    except subprocess.CalledProcessError as e:
        # ffmpeg/ffprobe could not read the file, so it is not a valid video
        raise InvalidMedia(e.stderr.decode(errors="ignore")[-300:])
    except subprocess.TimeoutExpired:
        raise InvalidMedia("ffmpeg timed out")


def _process_video(media, src, tmp):
    probe = json.loads(_run([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_streams", "-show_format", src,
    ], PROBE_TIMEOUT).stdout)

    video = next((s for s in probe.get("streams", [])
                  if s.get("codec_type") == "video"), None)
    if video is None:
        raise InvalidMedia("No video stream")

    try:
        duration = float(probe["format"]["duration"])
    except (KeyError, ValueError):
        raise InvalidMedia("Unknown duration")
    width, height = video.get("width"), video.get("height")

    if not width or not height or max(width, height) > MAX_VIDEO_DIM:
        raise InvalidMedia("Bad or too large resolution")
    if not 0 < duration <= MAX_VIDEO_SECONDS:
        raise InvalidMedia("Bad duration")

    mp4 = os.path.join(tmp, "720.mp4")
    _run([
        "ffmpeg", "-y", "-i", src,
        "-map", "0:v:0", "-map", "0:a:0?",
        "-vf", "scale=-2:'min(720,trunc(ih/2)*2)'",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        mp4,
    ], TRANSCODE_TIMEOUT)

    thumb = os.path.join(tmp, "thumb.jpg")
    _run([
        "ffmpeg", "-y", "-ss", str(min(1.0, duration / 2)), "-i", src,
        "-frames:v", "1", "-vf", "scale=720:-2", thumb,
    ], PROBE_TIMEOUT)

    # Report the size of the processed video, which is what the player sees.
    out = json.loads(_run([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height", "-of", "json", mp4,
    ], PROBE_TIMEOUT).stdout)["streams"][0]
    media.width, media.height = out["width"], out["height"]
    media.duration_sec = duration

    base = f"processed/{media.owner_id}/{media.id}"
    storage.upload_media(mp4, f"{base}/720.mp4", "video/mp4")
    storage.upload_media(thumb, f"{base}/thumb.jpg", "image/jpeg")
    media.variants = {"mp4_720": f"{base}/720.mp4", "thumb": f"{base}/thumb.jpg"}