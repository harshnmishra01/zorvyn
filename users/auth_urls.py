from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenBlacklistView
from drf_spectacular.utils import extend_schema
from users.views import RegisterView, ChangePasswordView

# Decorate JWT views for Swagger grouping
TokenObtainPairView = extend_schema(tags=["Auth"])(TokenObtainPairView)
TokenRefreshView = extend_schema(tags=["Auth"])(TokenRefreshView)
TokenBlacklistView = extend_schema(tags=["Auth"])(TokenBlacklistView)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("login/", TokenObtainPairView.as_view(), name="auth-login"),
    path("token/refresh/", TokenRefreshView.as_view(), name="auth-token-refresh"),
    path("logout/", TokenBlacklistView.as_view(), name="auth-logout"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
]