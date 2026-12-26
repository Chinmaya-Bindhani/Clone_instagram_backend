from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import  AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken,TokenError
from rest_framework_simplejwt.tokens import  RefreshToken


class SessionJWTAuthentication(SessionAuthentication):
    def authenticate(self, request):
        access = request.session.get("access")
        if not access:
            return None

        jwt_auth = JWTAuthentication()
        try:
            token = jwt_auth.get_user(access)
        except InvalidToken:
            token = self.refresh_access(request)

        user = jwt_auth.get_user(token)
        self.enforce_csrf(request)
        return user,token

    def refresh_access(self,request):
        try:
            token = RefreshToken(request.session["refresh"]).access_token
        except(KeyError,TokenError):
            request.session.flush()
            raise AuthenticationFailed("session expired log in again")
        request.session["access"] = str(token)
        return token

    def authenticate_header(self, request):  # runs when auth fails
        return "Session"