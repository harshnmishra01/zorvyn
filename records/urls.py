from django.urls import path
from .views import (
    FinancialRecordListCreateView,
    FinancialRecordDetailView,
    CategoryListCreateView,
    CategoryDetailView,
)

urlpatterns = [
    path("", FinancialRecordListCreateView.as_view(), name="record-list-create"),
    path("<int:pk>/", FinancialRecordDetailView.as_view(), name="record-detail"),
    path("categories/", CategoryListCreateView.as_view(), name="category-list-create"),
    path("categories/<int:pk>/", CategoryDetailView.as_view(), name="category-detail"),
]