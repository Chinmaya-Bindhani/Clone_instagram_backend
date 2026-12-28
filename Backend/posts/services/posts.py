from django.db import transaction 
from rest_framework.exceptions import ValidationError
from ..models import Media,Post

@transaction.atomic
def create_post(user,caption,media_ids):
    media = list(Media.objects.select_for_update().filter(
        id__in = media_ids,
        owner = user,
        post__isnull = True,
        status__in =[Media.Status.UPLOADED,Media.Status.PROCESSING,Media.Status.READY]
    ))
    if len(media) != len(media_ids):
        raise ValidationError({
            "media_ids":"Invalid already used or not uploaded"
        }) 
    post = Post.objects.create(author=user , caption=caption)
    order = {mid:n for n , mid in enumerate(media_ids)}
    for m in media:
        m.post = post
        m.position = order[m.id]
        m.save(update_fields=["post","position"])

    transaction.on_commit(lambda:publish_if_ready(post.id))
    return post

def publish_if_ready(post_id):
    with  transaction.atomic():
        post = Post.objects.select_for_update().get(pk=post_id)
        if post.status == Post.Status.PUBLISHED:
            return
        if not post.media.exclude(status=Media.Status.READY).exists():
            post.status = Post.Status.PUBLISHED
            post.save(update_fields=["status"])
            