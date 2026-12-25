from django.contrib.auth import authenticate,get_user_model
from django.contrib.auth.signals import user_logged_in
from django.http import HttpResponse
from django.middleware.csrf import rotate_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import  generics,status
from rest_framework.permissions import  AllowAny,IsAuthenticated
from rest_framework.response import  Response
from rest_framework.throttling import  ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import  RefreshToken


from . serialiser import LoginSerializer,RegisterSerializer,ViewMe

#========================================================================================================================================================
User = get_user_model()

def get_token(user):
    refresh = RefreshToken.for_user(user)
    refresh['role'] = ("admin" if user.is_superuser else "staff" if user.is_staff else "user")
    return {
        "refresh":str(refresh),
        "access":str(refresh.access_token) # private pem signature
    }

@ensure_csrf_cookie
def csrf(request):
    return HttpResponse(status=204)


class RegisterView(generics.CreateAPIView):
    serializer_class =  RegisterSerializer
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'register'

@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "login"
    throttle_classes = [ScopedRateThrottle]

    def post(self,request):
        serialiser = LoginSerializer(data=request.data)
        serialiser.is_valid(raise_exception=True)

        user = authenticate(
            request,
            username = serialiser.validated_data["email"],
            password = serialiser.validated_data["password"]
        )

        if user is None:
            return Response(
                {"detail":"invalid email or password"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        tokens = get_token(user)
        request.session.flush() # for dropping old session
        request.session["access"] = tokens["access"]
        request.session["refresh"] = tokens["refresh"]
        rotate_token(request._request)
        user_logged_in.send(sender=user.__class__, request=request, user = user)

        return Response({"user": ViewMe(user).data})

class MeView(generics.RetrieveAPIView):
    serializer_class = ViewMe
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        request.session.flush()  # deletes the session
        return Response(status=status.HTTP_204_NO_CONTENT)