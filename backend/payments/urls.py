# payments/urls.py

from django.urls import path
from .views import InitializePaymentView, PaymentWebhookView, VerifyPaymentView, PaymentHistoryView, RefundPaymentView

urlpatterns = [
    path('initialize/', InitializePaymentView.as_view(), name='init-payment'),
    path('webhook/', PaymentWebhookView.as_view(), name='payment-webhook'),
    path('verify/<int:payment_id>/', VerifyPaymentView.as_view(), name='verify-payment'),
    path('history/', PaymentHistoryView.as_view(), name='payment-history'),
    path('refund/<int:payment_id>/', RefundPaymentView.as_view(), name='refund-payment'),
]
