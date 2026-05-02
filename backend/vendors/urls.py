# vendors/urls.py

from django.urls import path
from .views import CreateVendorView, VendorDashboardView

urlpatterns = [
    path('create/', CreateVendorView.as_view(), name='create-vendor'),
    path('dashboard/', VendorDashboardView.as_view(), name='vendor-dashboard'),
]
