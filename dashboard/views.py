from rest_framework import serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiParameter

from users.permissions import IsAnalystOrAdmin, IsActiveUser
from .services import DashboardService


def positive_int(request, key, default, maximum=None):
    field = serializers.IntegerField(min_value=1, max_value=maximum)
    try:
        return field.run_validation(request.query_params.get(key, default))
    except serializers.ValidationError as exc:
        raise serializers.ValidationError({key: exc.detail}) from exc


@extend_schema(tags=["Dashboard"])
class SummaryView(APIView):
    """
    Overall financial summary — total income, expenses, net balance.
    Viewers see only their own records; Analysts and Admins see all.
    """
    permission_classes = [IsAuthenticated, IsActiveUser]

    def get(self, request):
        data = DashboardService.get_summary(user=request.user)
        return Response({"success": True, "data": data})


@extend_schema(tags=["Dashboard"])
class CategoryBreakdownView(APIView):
    """Income and expense totals grouped by category."""
    permission_classes = [IsAuthenticated, IsActiveUser]

    def get(self, request):
        data = DashboardService.get_category_breakdown(user=request.user)
        return Response({"success": True, "data": data})


@extend_schema(tags=["Dashboard"])
class MonthlyTrendsView(APIView):
    """Monthly income/expense totals for the past N months (default 12)."""
    permission_classes = [IsAuthenticated, IsAnalystOrAdmin, IsActiveUser]

    @extend_schema(
        parameters=[OpenApiParameter("months", int, description="Number of months to look back (default 12)")]
    )
    def get(self, request):
        months = positive_int(request, "months", 12, 1200)
        data = DashboardService.get_monthly_trends(user=request.user, months=months)
        return Response({"success": True, "data": data})


@extend_schema(tags=["Dashboard"])
class WeeklyTrendsView(APIView):
    """Weekly income/expense totals for the past N weeks (default 8)."""
    permission_classes = [IsAuthenticated, IsAnalystOrAdmin, IsActiveUser]

    @extend_schema(
        parameters=[OpenApiParameter("weeks", int, description="Number of weeks to look back (default 8)")]
    )
    def get(self, request):
        weeks = positive_int(request, "weeks", 8, 5200)
        data = DashboardService.get_weekly_trends(user=request.user, weeks=weeks)
        return Response({"success": True, "data": data})


@extend_schema(tags=["Dashboard"])
class RecentActivityView(APIView):
    """Most recent financial records (default 10)."""
    permission_classes = [IsAuthenticated, IsActiveUser]

    @extend_schema(
        parameters=[OpenApiParameter("limit", int, description="Number of records to return (default 10, max 50)")]
    )
    def get(self, request):
        limit = min(positive_int(request, "limit", 10), 50)
        data = DashboardService.get_recent_activity(user=request.user, limit=limit)
        return Response({"success": True, "data": data})