"""
PROJECT LEVEL URLS
"""
from django.contrib import admin
from django.urls import path,include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/',include("user.API.urls")),
    path('upload/',include("posts.urls")),
]
