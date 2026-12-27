from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import  AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken,TokenError
from rest_framework_simplejwt.tokens import  RefreshToken


class SessionJWTAuthentication(SessionAuthentication):
    def authenticate(self, request):
        access = request.session.get("access")
        if not access:
            return JWTAuthentication().authenticate(request)

        jwt_auth = JWTAuthentication()
        try:
            validated_token = jwt_auth.get_validated_token(access)
            user = jwt_auth.get_user(validated_token)
        except InvalidToken:
            token = self.refresh_access(request)
            validated_token = jwt_auth.get_validated_token(token)
            user = jwt_auth.get_user(validated_token)
        self.enforce_csrf(request)
        return user, validated_token

    def refresh_access(self,request):
        try:
            token = RefreshToken(request.session["refresh"]).access_token
        except(KeyError,TokenError):
            request.session.flush()
            raise AuthenticationFailed("session expired log in again")
        request.session["access"] = str(token)
        return str(token)

    def authenticate_header(self, request):  # runs when auth fails
        return "Session"