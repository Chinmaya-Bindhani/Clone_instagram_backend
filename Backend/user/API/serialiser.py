import re
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidatorError
from django.db import  IntegrityError,transaction
from rest_framework import  serializers

User = get_user_model()

def get_role(user):
    if user.is_superuser:
        return "admin"
    if user.is_staff:
        return "staff"
    return "user"

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True,max_length=8,trim_whitespace=False)
    confirm_password = serializers.CharField(write_only=True,max_length=8,trim_whitespace=False)

    class Meta:
        model = User
        fields =["id", "email", "username", "first_name", "last_name","password", "confirm_password"]
        read_only_fields=['id']

    def validate_email(self,value):
        value = value.lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("email is already there")
        return value
    def validate_username(self,value):
        value = value.lower()
        if not re.fullmatch(r"[a-z0-9_.]{3,30}",value):
            raise serializers.ValidationError("use 3-30 letters , numbers , _ or .")
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("this username is already exists ")
        return value
    def validate(self, value):
        password = value['password']
        if password != value.pop("confirm_password"):
            raise serializers.ValidationError({"confirm_password":"password doesn't match"})
        data ={k:v for k,v in value.items() if k != "password"}
        try:
            validate_password(password,User(**data))
        except DjangoValidatorError as exc:
            raise serializers.DjangoValidationError({"password":exc.messages})
        return value
    def create(self, validated_data):
        try:
            with transaction.atomic():
                return User.objects.create_user(**validated_data)
        except IntegrityError:
            raise serializers.ValidationError("email or username already exists ")

class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password =  serializers.CharField(write_only=True,max_length=128,trim_whitespace=False)

    def validate_email(self,value):
        return value.lower()


class ViewMe(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "username", "first_name", "last_name"]
