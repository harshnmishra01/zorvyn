from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.pagination import PageNumberPagination
from drf_spectacular.utils import extend_schema, OpenApiParameter

from users.permissions import IsAdmin, IsAnalystOrAdmin, IsActiveUser
from .models import FinancialRecord, Category
from .serializers import (
    FinancialRecordSerializer,
    FinancialRecordCreateSerializer,
    CategorySerializer,
)
from .filters import FinancialRecordFilter
from .services import RecordService, CategoryService


# ── Financial Records ──────────────────────────────────────────────────────────

@extend_schema(tags=["Records"])
class FinancialRecordListCreateView(APIView):
    """
    GET  — List records (all authenticated users).
    POST — Create a record (Analyst or Admin only).
    """

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsAnalystOrAdmin(), IsActiveUser()]
        return [IsAuthenticated(), IsActiveUser()]

    @extend_schema(
        parameters=[
            OpenApiParameter("type", str, description="Filter by income or expense"),
            OpenApiParameter("category", int, description="Filter by category id"),
            OpenApiParameter("date_from", str, description="Start date YYYY-MM-DD"),
            OpenApiParameter("date_to", str, description="End date YYYY-MM-DD"),
            OpenApiParameter("amount_min", float, description="Minimum amount"),
            OpenApiParameter("amount_max", float, description="Maximum amount"),
            OpenApiParameter("search", str, description="Search in notes"),
            OpenApiParameter("ordering", str, description="Order by date, amount, created_at"),
        ]
    )
    def get(self, request):
        queryset = RecordService.visible_to(request.user)

        # Apply filters manually (since we're not using GenericAPIView)
        filterset = FinancialRecordFilter(request.GET, queryset=queryset)
        if not filterset.is_valid():
            return Response(
                {"success": False, "errors": filterset.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        queryset = filterset.qs

        # Search in notes
        search = request.GET.get("search", "")
        if search:
            queryset = queryset.filter(notes__icontains=search)

        # Ordering
        ordering = request.GET.get("ordering", "-date")
        allowed_orderings = {"date", "-date", "amount", "-amount", "created_at", "-created_at"}
        if ordering in allowed_orderings:
            queryset = queryset.order_by(ordering, "-pk")

        # Pagination
        paginator = PageNumberPagination()
        paginator.page_size = 20
        page = paginator.paginate_queryset(queryset, request)
        serializer = FinancialRecordSerializer(page, many=True)
        return paginator.get_paginated_response({"success": True, "data": serializer.data})

    def post(self, request):
        serializer = FinancialRecordCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        record = RecordService.create(serializer.validated_data, user=request.user)
        return Response(
            {"success": True, "message": "Record created.", "data": FinancialRecordSerializer(record).data},
            status=status.HTTP_201_CREATED,
        )


@extend_schema(tags=["Records"])
class FinancialRecordDetailView(APIView):
    """
    GET    — Retrieve a record (all authenticated users).
    PATCH  — Update a record (Analyst or Admin only).
    DELETE — Soft-delete a record (Admin only).
    """

    def get_permissions(self):
        if self.request.method == "PATCH":
            return [IsAuthenticated(), IsAnalystOrAdmin(), IsActiveUser()]
        if self.request.method == "DELETE":
            return [IsAuthenticated(), IsAdmin(), IsActiveUser()]
        return [IsAuthenticated(), IsActiveUser()]

    def get(self, request, pk):
        record = RecordService.get_by_id(pk, request.user)
        return Response({"success": True, "data": FinancialRecordSerializer(record).data})

    def patch(self, request, pk):
        record = RecordService.get_by_id(pk, request.user)
        serializer = FinancialRecordCreateSerializer(record, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = RecordService.update(record, serializer.validated_data)
        return Response({"success": True, "data": FinancialRecordSerializer(updated).data})

    def delete(self, request, pk):
        record = RecordService.get_by_id(pk, request.user)
        RecordService.soft_delete(record)
        return Response({"success": True, "message": "Record deleted."}, status=status.HTTP_200_OK)


# ── Categories ─────────────────────────────────────────────────────────────────

@extend_schema(tags=["Records"])
class CategoryListCreateView(APIView):
    """
    GET  — List all categories (all authenticated users).
    POST — Create a category (Admin only).
    """

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsAdmin(), IsActiveUser()]
        return [IsAuthenticated(), IsActiveUser()]

    def get(self, request):
        categories = CategoryService.get_all()
        serializer = CategorySerializer(categories, many=True)
        return Response({"success": True, "data": serializer.data})

    def post(self, request):
        serializer = CategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        category = CategoryService.create(serializer.validated_data)
        return Response(
            {"success": True, "message": "Category created.", "data": CategorySerializer(category).data},
            status=status.HTTP_201_CREATED,
        )


@extend_schema(tags=["Records"])
class CategoryDetailView(APIView):
    """
    GET    — Retrieve a category.
    PATCH  — Update a category (Admin only).
    DELETE — Delete a category (Admin only).
    """

    def get_permissions(self):
        if self.request.method in ("PATCH", "DELETE"):
            return [IsAuthenticated(), IsAdmin(), IsActiveUser()]
        return [IsAuthenticated(), IsActiveUser()]

    def get(self, request, pk):
        category = CategoryService.get_by_id(pk)
        return Response({"success": True, "data": CategorySerializer(category).data})

    def patch(self, request, pk):
        category = CategoryService.get_by_id(pk)
        serializer = CategorySerializer(category, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = CategoryService.update(category, serializer.validated_data)
        return Response({"success": True, "data": CategorySerializer(updated).data})

    def delete(self, request, pk):
        category = CategoryService.get_by_id(pk)
        CategoryService.delete(category)
        return Response({"success": True, "message": "Category deleted."}, status=status.HTTP_200_OK)