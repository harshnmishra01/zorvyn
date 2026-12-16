from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncMonth, TruncWeek
from records.models import RecordType
from records.services import RecordService


class DashboardService:

    @staticmethod
    def get_summary(user) -> dict:
        qs = RecordService.visible_to(user)
        totals = qs.aggregate(
            total_income=Sum("amount", filter=Q(type=RecordType.INCOME)),
            total_expenses=Sum("amount", filter=Q(type=RecordType.EXPENSE)),
            total_records=Count("id"),
        )
        income = totals["total_income"] or 0
        expenses = totals["total_expenses"] or 0
        return {
            "total_income": income,
            "total_expenses": expenses,
            "net_balance": income - expenses,
            "total_records": totals["total_records"],
        }

    @staticmethod
    def get_category_breakdown(user) -> list:
        qs = RecordService.visible_to(user)
        rows = (
            qs.values("category__id", "category__name", "type")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("category__name", "type")
        )
        return [
            {
                "category_id": r["category__id"],
                "category_name": r["category__name"] or "Uncategorised",
                "type": r["type"],
                "total": r["total"],
                "count": r["count"],
            }
            for r in rows
        ]

    @staticmethod
    def get_monthly_trends(user, months: int = 12) -> list:
        from django.utils import timezone
        from dateutil.relativedelta import relativedelta

        since = timezone.now().date() - relativedelta(months=months)
        qs = RecordService.visible_to(user).filter(date__gte=since)
        rows = (
            qs.annotate(month=TruncMonth("date"))
            .values("month", "type")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("month", "type")
        )
        return [
            {
                "month": r["month"].strftime("%Y-%m"),
                "type": r["type"],
                "total": r["total"],
                "count": r["count"],
            }
            for r in rows
        ]

    @staticmethod
    def get_weekly_trends(user, weeks: int = 8) -> list:
        from django.utils import timezone
        from dateutil.relativedelta import relativedelta

        since = timezone.now().date() - relativedelta(weeks=weeks)
        qs = RecordService.visible_to(user).filter(date__gte=since)
        rows = (
            qs.annotate(week=TruncWeek("date"))
            .values("week", "type")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("week", "type")
        )
        return [
            {
                "week_start": r["week"].strftime("%Y-%m-%d"),
                "type": r["type"],
                "total": r["total"],
                "count": r["count"],
            }
            for r in rows
        ]

    @staticmethod
    def get_recent_activity(user, limit: int = 10) -> list:
        from records.serializers import FinancialRecordSerializer
        qs = RecordService.visible_to(user).order_by("-date", "-created_at", "-pk")[:limit]
        return FinancialRecordSerializer(qs, many=True).data