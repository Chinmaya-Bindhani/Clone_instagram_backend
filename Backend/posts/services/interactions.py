from django.db import  transaction
from django.db.models import  F
from rest_framework.exceptions import  ValidationError
from .. models import Comment,Like,Post

@transaction.atomic
def like_post(user,post_id):
    _, created = Like.objects.get_or_create(user=user,post_id=post_id)
    if created:
        Post.objects.filter(pk=post_id).update(like_count=F("like_count")+1)
    return Post.objects.values_list("like_count",flat=True).get(pk=post_id)

@transaction.atomic
def unlike_post(user,post_id):
    deleted , _ = Like.objects.filter(user = user, post_id = post_id).delete()
    if deleted:
        Post.objects.filter(pk=post_id).update(like_count = F("like_count")-1)
    return Post.objects.values_list("like_count",flat=True).get(pk = post_id)


@transaction.atomic
def add_comment(user,post,text,parent_id=None):
    parent_pk = reply_to_user_id = None
    if parent_id:
        target = Comment.objects.filter(pk=parent_id,post=post).first()
        if target is None:
            raise ValidationError({
                "parent_id":"comment not found on this post "
            })
        parent_pk=target.parent_id or target.id
        reply_to_user_id= target.user_id
    comment = Comment.objects.create(
        post = post,
        user = user,
        text = text,
        parent_id= parent_pk,
        reply_to_user_id= reply_to_user_id
    )
    Post.objects.filter(pk=post.pk).update(comment_count = F("comment_count")+1)
    if parent_pk:
        Comment.objects.filter(pk = parent_pk).update(reply_count= F("reply_count")+1)
    return comment

@transaction.atomic
def delete_comment(comment):
    if comment.parent_id:
        removed = 1
        Comment.objects.filter(pk=comment.parent_id).update(
            reply_count=F("reply_count") - 1)
    else:
        removed = 1 + comment.replies.count()
    Post.objects.filter(pk=comment.post_id).update(
        comment_count=F("comment_count") - removed)
    comment.delete()




































