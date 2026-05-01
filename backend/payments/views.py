# payments/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from orders.models import Order
from .models import Payment

class InitializePaymentView(APIView):
    def post(self, request):
        order = Order.objects.get(id=request.data.get("order_id"))

        payment = Payment.objects.create(
            order=order,
            status="pending",
            provider="paystack"
        )

        # simulate payment link
        return Response({
            "payment_url": f"https://fakepay.com/{payment.id}"
        })
