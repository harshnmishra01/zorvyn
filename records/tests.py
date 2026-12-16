from django.db import IntegrityError, transaction
from rest_framework.test import APITestCase

from users.models import Role, User
from .models import FinancialRecord


class RecordTests(APITestCase):
    url = "/api/v1/records/"
    payload = {"date": "2026-02-01", "amount": "23.40", "type": "income"}

    @classmethod
    def setUpTestData(cls):
        cls.viewer = User.objects.create_user("reader@example.test")
        cls.analyst = User.objects.create_user("author@example.test", role=Role.ANALYST)
        cls.admin = User.objects.create_user("admin@example.test", role=Role.ADMIN)
        cls.row = FinancialRecord.objects.create(created_by=cls.analyst, **cls.payload)
        cls.detail = f"{cls.url}{cls.row.pk}/"

    def test_authentication_required(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_viewer_list_and_detail_match(self):
        own = FinancialRecord.objects.create(created_by=self.viewer, **self.payload)
        self.client.force_authenticate(self.viewer)
        self.assertEqual(self.client.get(self.url).data["count"], 1)
        self.assertEqual(self.client.get(f"{self.url}{own.pk}/").status_code, 200)
        self.assertEqual(self.client.get(self.detail).status_code, 404)
        self.assertEqual(self.client.post(self.url, self.payload).status_code, 403)
        self.assertEqual(self.client.patch(self.detail, {"amount": 10}).status_code, 403)

    def test_analyst_writes_and_admin_soft_deletes(self):
        self.client.force_authenticate(self.analyst)
        self.assertEqual(self.client.post(self.url, self.payload).status_code, 201)
        self.assertEqual(self.client.patch(self.detail, {"amount": 10}).status_code, 200)
        self.assertEqual(self.client.delete(self.detail).status_code, 403)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.delete(self.detail).status_code, 200)
        self.assertTrue(FinancialRecord.all_objects.get(pk=self.row.pk).is_deleted)
        self.assertEqual(self.client.get(self.detail).status_code, 404)
        self.assertEqual(self.client.get(self.url).data["count"], 1)

    def test_invalid_records(self):
        self.client.force_authenticate(self.analyst)
        for data in ({}, {**self.payload, "amount": 0}, {**self.payload, "date": "2026-02-30"}):
            with self.subTest(data=data):
                self.assertEqual(self.client.post(self.url, data).status_code, 400)

    def test_database_rejects_negative_amount(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            FinancialRecord.objects.filter(pk=self.row.pk).update(amount=-1)

    def test_filters_and_stable_pagination(self):
        self.client.force_authenticate(self.analyst)
        FinancialRecord.objects.bulk_create([FinancialRecord(**self.payload) for _ in range(21)])
        first = self.client.get(self.url + "?type=income&amount_min=20").data
        second = self.client.get(self.url + "?page=2").data
        records = first["results"]["data"] + second["results"]["data"]
        self.assertEqual(len({row["id"] for row in records}), 22)
        self.assertEqual(self.client.get(self.url + "?amount_max=1").data["count"], 0)
