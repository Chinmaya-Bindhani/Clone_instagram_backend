from django.urls import path
from . import views

urlpatterns = [
    path("uploads/", views.UploadInitView.as_view()),
    path("uploads/<uuid:media_id>/complete/", views.UploadCompleteView.as_view()),
    path("posts/", views.PostListCreateView.as_view()),
    path("posts/<int:pk>/", views.PostDetailView.as_view()),
    path("posts/<int:pk>/like/", views.PostLikeView.as_view()),
    path("posts/<int:pk>/comments/", views.CommentListCreateView.as_view()),
    path("comments/<int:pk>/replies/", views.ReplyListView.as_view()),
    path("comments/<int:pk>/", views.CommentDeleteView.as_view()),
]