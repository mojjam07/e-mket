# payments/views.py
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from orders.models import Order
from services.order_service import OrderService
from .models import Payment
from .serializers import PaymentSerializer


class InitializePaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        order_id = request.data.get("order_id")
        order = get_object_or_404(Order, id=order_id, user=request.user)

        payment = Payment.objects.create(
            order=order,
            status="pending",
            provider="paystack"
        )

        # simulate payment link
        return Response({
            "payment_id": payment.id,
            "payment_url": f"https://fakepay.com/{payment.id}",
            "amount": float(order.total_price)
        })


class VerifyPaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, payment_id):
        payment = get_object_or_404(Payment, id=payment_id, order__user=request.user)
        serializer = PaymentSerializer(payment)
        return Response(serializer.data)


class PaymentHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        payments = Payment.objects.filter(order__user=request.user).order_by("-created_at")
        serializer = PaymentSerializer(payments, many=True)
        return Response(serializer.data)


class PaymentWebhookView(APIView):
    authentication_classes = []  # external service
    permission_classes = []

    def post(self, request):
        data = request.data

        transaction_id = data.get("transaction_id")
        status = data.get("status")
        
        if not transaction_id:
            return Response({"error": "transaction_id required"}, status=400)

        payment = Payment.objects.get_or_none(transaction_id=transaction_id)
        
        if payment:
            if status == "success":
                payment.status = "success"
                payment.save()
                # update order
                try:
                    OrderService.update_status(payment.order, "paid")
                except Exception:
                    pass  # already updated
            elif status == "failed":
                payment.status = "failed"
                payment.save()

        return Response({"message": "ok"})
