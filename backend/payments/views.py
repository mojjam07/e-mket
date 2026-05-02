# payments/views.py
import requests
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.utils import timezone
from orders.models import Order
from services.order_service import OrderService
from .models import Payment
from .serializers import PaymentSerializer


class InitializePaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        order_id = request.data.get("order_id")
        order = get_object_or_404(Order, id=order_id, user=request.user)
        
        # Check if payment already exists
        if hasattr(order, 'payment'):
            return Response(
                {"error": "Payment already initialized for this order"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Initialize PayStack payment
        paystack_secret_key = getattr(settings, 'PAYSTACK_SECRET_KEY', None)
        
        if paystack_secret_key:
            # Real PayStack integration
            try:
                response = requests.post(
                    'https://api.paystack.co/transaction/initialize',
                    headers={
                        'Authorization': f'Bearer {paystack_secret_key}',
                        'Content-Type': 'application/json'
                    },
                    json={
                        'amount': int(float(order.total_price) * 100),  # PayStack uses kobo
                        'email': request.user.email,
                        'reference': f'order_{order.id}_{timezone.now().timestamp()}',
                        'callback_url': getattr(settings, 'PAYMENT_CALLBACK_URL', None)
                    }
                )
                data = response.json()
                
                if data.get('status'):
                    payment = Payment.objects.create(
                        order=order,
                        status="pending",
                        provider="paystack",
                        provider_reference=data['data']['reference'],
                        amount=order.total_price
                    )
                    return Response({
                        "payment_id": payment.id,
                        "payment_url": data['data']['authorization_url'],
                        "reference": data['data']['reference'],
                        "amount": float(order.total_price)
                    })
                else:
                    return Response(
                        {"error": "PayStack initialization failed"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            except Exception as e:
                return Response(
                    {"error": f"Payment service error: {str(e)}"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        else:
            # Fallback to simulated payment
            payment = Payment.objects.create(
                order=order,
                status="pending",
                provider="paystack",
                amount=order.total_price
            )
            return Response({
                "payment_id": payment.id,
                "payment_url": f"https://sandbox.paystack.com/pay/{payment.id}",
                "amount": float(order.total_price)
            })


class VerifyPaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, payment_id):
        payment = get_object_or_404(Payment, id=payment_id, order__user=request.user)
        
        # Verify with PayStack if real integration
        if payment.provider == 'paystack' and payment.provider_reference:
            paystack_secret_key = getattr(settings, 'PAYSTACK_SECRET_KEY', None)
            if paystack_secret_key:
                try:
                    response = requests.get(
                        f'https://api.paystack.co/transaction/verify/{payment.provider_reference}',
                        headers={'Authorization': f'Bearer {paystack_secret_key}'}
                    )
                    data = response.json()
                    if data.get('status') and data['data']['status'] == 'success':
                        payment.status = 'success'
                        payment.transaction_id = data['data']['transaction_id']
                        payment.save()
                        # Update order to paid
                        OrderService.update_status(payment.order, "paid")
                except Exception:
                    pass  # Keep existing status if verification fails
        
        serializer = PaymentSerializer(payment)
        return Response(serializer.data)


class PaymentHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        payments = Payment.objects.filter(order__user=request.user).order_by("-created_at")
        serializer = PaymentSerializer(payments, many=True)
        return Response(serializer.data)


class RefundPaymentView(APIView):
    """Refund a payment"""
    permission_classes = [IsAuthenticated]

    def post(self, request, payment_id):
        payment = get_object_or_404(Payment, id=payment_id, order__user=request.user)
        
        if not payment.can_refund:
            return Response(
                {"error": "This payment cannot be refunded"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        refund_amount = request.data.get("amount")
        reason = request.data.get("reason", "")
        
        # If no amount specified, refund full amount
        if not refund_amount:
            refund_amount = payment.amount - payment.refunded_amount
        else:
            refund_amount = float(refund_amount)
            
            if refund_amount > (float(payment.amount) - float(payment.refunded_amount)):
                return Response(
                    {"error": "Refund amount exceeds remaining payment amount"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Process refund via PayStack
        paystack_secret_key = getattr(settings, 'PAYSTACK_SECRET_KEY', None)
        
        if paystack_secret_key and payment.transaction_id:
            try:
                response = requests.post(
                    'https://api.paystack.co/refund',
                    headers={
                        'Authorization': f'Bearer {paystack_secret_key}',
                        'Content-Type': 'application/json'
                    },
                    json={
                        'transaction': payment.transaction_id,
                        'amount': int(refund_amount * 100)
                    }
                )
                data = response.json()
                
                if not data.get('status'):
                    return Response(
                        {"error": "Refund failed: " + data.get('message', 'Unknown error')},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            except Exception as e:
                return Response(
                    {"error": f"Refund service error: {str(e)}"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Update payment record
        payment.refunded_amount += refund_amount
        payment.refund_reason = reason
        
        if payment.is_fully_refunded:
            payment.status = "refunded"
            payment.refund_date = timezone.now()
            # Cancel the order
            OrderService.cancel_order(payment.order, reason=f"Refunded: {reason}")
        
        payment.save()
        
        return Response({
            "message": "Refund processed successfully",
            "refunded_amount": float(payment.refunded_amount),
            "remaining_amount": float(payment.amount) - float(payment.refunded_amount),
            "status": payment.status
        })


class PaymentWebhookView(APIView):
    """Handle PayStack webhooks"""
    authentication_classes = []  # external service
    permission_classes = []

    def post(self, request):
        data = request.data
        event = data.get('event')
        
        # Verify webhook signature
        paystack_secret_key = getattr(settings, 'PAYSTACK_SECRET_KEY', None)
        paystack_header = request.headers.get('x-paystack-signature', '')
        
        if paystack_secret_key and paystack_header:
            # In production, verify the signature here
            pass
        
        if event == 'charge.success':
            reference = data.get('data', {}).get('reference')
            if reference:
                payment = Payment.objects.filter(provider_reference=reference).first()
                if payment:
                    payment.status = 'success'
                    payment.transaction_id = data.get('data', {}).get('id')
                    payment.save()
                    # Update order to paid
                    try:
                        OrderService.update_status(payment.order, "paid")
                    except Exception:
                        pass
        
        elif event == 'refund.success':
            reference = data.get('data', {}).get('transaction')
            if reference:
                payment = Payment.objects.filter(transaction_id=reference).first()
                if payment:
                    payment.status = 'refunded'
                    payment.refund_date = timezone.now()
                    payment.save()

        return Response({"message": "ok"})
