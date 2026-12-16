from datetime import timedelta

from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from .models import Role, User


class AccountTests(APITestCase):
    auth = "/api/v1/auth/"
    credentials = {"email": "member@example.test", "password": "local-only-sample-82!"}

    def setUp(self):
        self.user = User.objects.create_user(**self.credentials)

    def test_registration_assigns_viewer(self):
        data = dict(self.credentials, email="new@example.test", name="New",
                    password_confirm=self.credentials["password"], role=Role.ADMIN)
        response = self.client.post(self.auth + "register/", data)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["data"]["role"], Role.VIEWER)

    def test_profile_edits_only_change_name(self):
        self.client.force_authenticate(self.user)
        self.client.patch("/api/v1/users/me/", {"name": "Sam", "role": Role.ADMIN, "is_active": False})
        self.user.refresh_from_db()
        self.assertEqual((self.user.name, self.user.role, self.user.is_active), ("Sam", Role.VIEWER, True))

    def test_refresh_rotation_and_logout(self):
        pair = self.client.post(self.auth + "login/", self.credentials).data
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + pair["access"])
        self.assertEqual(self.client.get("/api/v1/users/me/").status_code, 200)
        self.client.credentials()
        url = self.auth + "token/refresh/"
        old = {"refresh": pair["refresh"]}
        new = {"refresh": self.client.post(url, old).data["refresh"]}
        self.assertEqual(self.client.post(url, old).status_code, 401)
        self.assertEqual(self.client.post(self.auth + "logout/", new).status_code, 200)
        self.assertEqual(self.client.post(url, new).status_code, 401)

    def test_expired_access_token(self):
        token = AccessToken.for_user(self.user)
        token.set_exp(lifetime=timedelta(minutes=-1))
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(self.client.get("/api/v1/users/me/").status_code, 401)

    def test_invalid_login(self):
        data = dict(self.credentials, password="invalid")
        self.assertEqual(self.client.post(self.auth + "login/", data).status_code, 401)
