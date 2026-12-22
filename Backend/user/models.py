from django.db import models
from django.contrib.auth.models import BaseUserManager, AbstractUser

class CustomUserManager(BaseUserManager):
    def create_user(self,email,username,password=None,**kwargs):
        if not email:
            raise ValueError("email is required")
        email = self.normalize_email(email)
        user = self.model(email=email,username=username,**kwargs)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user
    def create_superuser(self,email,username,password,**kwargs):
        kwargs.setdefault("is_staff", True)
        kwargs.setdefault("is_superuser", True)
        return self.create_user(email,username,password,**kwargs)

#custom class for email verifications
class CustomUserModel(AbstractUser):
    email = models.EmailField(max_length=255, unique=True,db_index=True)
    username = models.CharField(max_length=200,unique=True,db_index=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)

    date_joined = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CustomUserManager()
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username','first_name','last_name']



