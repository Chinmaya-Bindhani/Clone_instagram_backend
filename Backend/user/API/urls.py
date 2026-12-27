from django.urls import  path
from .views import RegisterView,LoginView,MeView,LogoutView,csrf

urlpatterns=[
    path("csrf/", csrf),
    path('login/',LoginView.as_view(),name="login"),
    path("register/",RegisterView.as_view(),name="Register"),
    path("me/",MeView.as_view(),name="Profile"),
    path("logout/",LogoutView.as_view(),name="logout")


]