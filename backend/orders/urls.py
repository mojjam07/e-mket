# orders/urls.py

from django.urls import path
from .views import CreateOrderView, OrderListView, OrderDetailView, UpdateOrderStatusView

urlpatterns = [
    path('create/', CreateOrderView.as_view(), name='create-order'),
    path('list/', OrderListView.as_view(), name='order-list'),
    path('<int:order_id>/', OrderDetailView.as_view(), name='order-detail'),
    path('<int:order_id>/status/', UpdateOrderStatusView.as_view(), name='update-order-status'),
]
