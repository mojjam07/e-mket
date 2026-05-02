# payments/urls.py

from django.urls import path
from .views import InitializePaymentView, PaymentWebhookView, VerifyPaymentView, PaymentHistoryView

urlpatterns = [
    path('initialize/', InitializePaymentView.as_view(), name='init-payment'),
    path('webhook/', PaymentWebhookView.as_view(), name='payment-webhook'),
    path('verify/<int:payment_id>/', VerifyPaymentView.as_view(), name='verify-payment'),
    path('history/', PaymentHistoryView.as_view(), name='payment-history'),
]
