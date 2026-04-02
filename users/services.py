from django.contrib.auth import authenticate
from rest_framework.exceptions import AuthenticationFailed, ValidationError, NotFound
from .models import User


class UserService:
    @staticmethod
    def register(validated_data: dict) -> User:
        return User.objects.create_user(**validated_data)

    @staticmethod
    def get_all_users():
        return User.objects.all()

    @staticmethod
    def get_user_by_id(user_id: int) -> User:
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            raise NotFound(f"User with id={user_id} not found.")

    @staticmethod
    def update_user(user: User, validated_data: dict) -> User:
        for attr, value in validated_data.items():
            setattr(user, attr, value)
        user.save()
        return user

    @staticmethod
    def change_password(user: User, old_password: str, new_password: str) -> None:
        if not user.check_password(old_password):
            raise ValidationError({"old_password": "Current password is incorrect."})
        user.set_password(new_password)
        user.save()

    @staticmethod
    def toggle_active(user: User, is_active: bool) -> User:
        user.is_active = is_active
        user.save()
        return user