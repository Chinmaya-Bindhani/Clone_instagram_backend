from django.urls import path
from . import views

urlpatterns = [
    path("uploads/", views.UploadInitView.as_view()),
    path("uploads/<uuid:media_id>/complete/", views.UploadCompleteView.as_view()),
]