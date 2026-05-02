# vendors/urls.py

from django.urls import path
from .views import (
    CreateVendorView,
    VendorDashboardView,
    VendorProductsView,
    VendorProductDetailView,
    VendorListView,
    VendorVerifyView,
    AdminPlatformStatsView,
    AdminOrderManagementView,
)

urlpatterns = [
    path('create/', CreateVendorView.as_view(), name='create-vendor'),
    path('dashboard/', VendorDashboardView.as_view(), name='vendor-dashboard'),
    path('products/', VendorProductsView.as_view(), name='vendor-products'),
    path('products/<int:product_id>/', VendorProductDetailView.as_view(), name='vendor-product-detail'),
    path('list/', VendorListView.as_view(), name='vendor-list'),
    path('<int:vendor_id>/verify/', VendorVerifyView.as_view(), name='vendor-verify'),
    
    # Admin endpoints
    path('admin/stats/', AdminPlatformStatsView.as_view(), name='admin-stats'),
    path('admin/orders/', AdminOrderManagementView.as_view(), name='admin-orders'),
]
