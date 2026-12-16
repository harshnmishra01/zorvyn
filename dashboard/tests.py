from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import patch

from rest_framework.test import APITestCase

from records.models import Category, FinancialRecord
from users.models import Role, User
from .services import DashboardService


class ReportTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.analyst = User.objects.create_user("analyst@example.test", role=Role.ANALYST)
        cls.viewer = User.objects.create_user("viewer@example.test")
        cls.category = Category.objects.create(name="Sales")

    def row(self, day, amount="2.50", kind="income", **kwargs):
        return FinancialRecord.objects.create(
            date=day, type=kind, amount=amount, category=self.category, **kwargs
        )

    def test_empty_balance(self):
        self.assertEqual(DashboardService.get_summary(self.viewer)["net_balance"], 0)

    def test_totals_exclude_deleted_and_scope_viewer(self):
        self.row("2026-01-01", created_by=self.viewer)
        self.row("2026-01-02", "1.20", "expense", created_by=self.analyst)
        self.row("2026-01-03", is_deleted=True, created_by=self.viewer)
        self.assertEqual(DashboardService.get_summary(self.viewer)["total_records"], 1)
        self.assertEqual(DashboardService.get_summary(self.analyst)["net_balance"], Decimal("1.30"))
        self.assertEqual(DashboardService.get_category_breakdown(self.viewer)[0]["count"], 1)

    @patch("django.utils.timezone.now")
    def test_month_boundary_in_same_week(self, clock):
        clock.return_value = datetime(2026, 2, 3, tzinfo=UTC)
        self.row("2026-01-31")
        self.row("2026-02-01")
        self.row("2026-02-02")
        self.row("2025-01-01")
        months = DashboardService.get_monthly_trends(self.analyst, months=2)
        self.assertEqual([(m["month"], m["count"]) for m in months], [("2026-01", 1), ("2026-02", 2)])
        weeks = DashboardService.get_weekly_trends(self.analyst, weeks=2)
        self.assertEqual([(w["week_start"], w["total"]) for w in weeks],
                         [("2026-01-26", 5), ("2026-02-02", Decimal("2.50"))])

    def test_recent_activity_uses_one_query_including_creator_names(self):
        for count in (1, 10):
            for _ in range(count - FinancialRecord.objects.count()):
                self.row("2026-01-01", created_by=self.viewer)
            with self.assertNumQueries(1):
                rows = DashboardService.get_recent_activity(self.analyst)
                self.assertEqual(len(rows), count)
                self.assertIn("created_by_name", rows[0])

    def test_invalid_report_parameters(self):
        self.client.force_authenticate(self.analyst)
        for query in ("trends/weekly/?weeks=no", "trends/monthly/?months=0",
                      "recent-activity/?limit=-1", "trends/monthly/?months=999999"):
            with self.subTest(query=query):
                self.assertEqual(self.client.get("/api/v1/dashboard/" + query).status_code, 400)

    def test_trends_require_analyst(self):
        self.client.force_authenticate(self.viewer)
        self.assertEqual(self.client.get("/api/v1/dashboard/trends/monthly/").status_code, 403)
