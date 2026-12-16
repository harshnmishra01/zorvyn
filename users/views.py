from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from drf_spectacular.utils import extend_schema, extend_schema_view

from .models import User
from .serializers import (
    RegisterSerializer,
    ProfileSerializer,
    UserSerializer,
    UserUpdateSerializer,
    ChangePasswordSerializer,
)
from .permissions import IsAdmin, IsActiveUser
from .services import UserService


# ── Auth views (no login required) ────────────────────────────────────────────

@extend_schema(tags=["Auth"])
class RegisterView(generics.CreateAPIView):
    """Register a new user account. Default role: Viewer."""
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {"success": True, "message": "Account created.", "data": UserSerializer(user).data},
            status=status.HTTP_201_CREATED,
        )


# ── Current user ───────────────────────────────────────────────────────────────

@extend_schema(tags=["Users"])
class MeView(APIView):
    """Retrieve or update the currently authenticated user's profile."""
    permission_classes = [IsAuthenticated, IsActiveUser]

    def get(self, request):
        return Response({"success": True, "data": UserSerializer(request.user).data})

    def patch(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = UserService.update_user(request.user, serializer.validated_data)
        return Response({"success": True, "data": UserSerializer(user).data})


@extend_schema(tags=["Auth"])
class ChangePasswordView(APIView):
    """Change own password."""
    permission_classes = [IsAuthenticated, IsActiveUser]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        UserService.change_password(
            request.user,
            serializer.validated_data["old_password"],
            serializer.validated_data["new_password"],
        )
        return Response({"success": True, "message": "Password updated successfully."})


# ── Admin-only user management ─────────────────────────────────────────────────

@extend_schema(tags=["Users"])
class UserListView(generics.ListAPIView):
    """List all users. Admin only."""
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    queryset = User.objects.all()
    search_fields = ["name", "email"]
    ordering_fields = ["created_at", "name", "role"]


@extend_schema(tags=["Users"])
class UserDetailView(APIView):
    """Retrieve, update, or deactivate a specific user. Admin only."""
    permission_classes = [IsAuthenticated, IsAdmin]

    def _get_user(self, pk):
        return UserService.get_user_by_id(pk)

    def get(self, request, pk):
        user = self._get_user(pk)
        return Response({"success": True, "data": UserSerializer(user).data})

    def patch(self, request, pk):
        user = self._get_user(pk)
        serializer = UserUpdateSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = UserService.update_user(user, serializer.validated_data)
        return Response({"success": True, "data": UserSerializer(updated).data})

    def delete(self, request, pk):
        user = self._get_user(pk)
        UserService.toggle_active(user, is_active=False)
        return Response({"success": True, "message": f"User '{user.email}' deactivated."})