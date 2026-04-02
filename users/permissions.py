from rest_framework.permissions import BasePermission
from .models import Role


class IsAdmin(BasePermission):
    """Only users with the Admin role."""
    message = "You must be an Admin to perform this action."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == Role.ADMIN)


class IsAnalystOrAdmin(BasePermission):
    """Analyst or Admin — can read records and access insights."""
    message = "You must be an Analyst or Admin to perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in (Role.ANALYST, Role.ADMIN)
        )


class IsActiveUser(BasePermission):
    """Rejects inactive (deactivated) accounts."""
    message = "Your account has been deactivated."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_active)