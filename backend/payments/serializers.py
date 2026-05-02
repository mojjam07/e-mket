# payments/serializers.py
from rest_framework import serializers
from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    order_id = serializers.IntegerField(source="order.id", read_only=True)
    can_refund = serializers.BooleanField(read_only=True)
    is_fully_refunded = serializers.BooleanField(read_only=True)

    class Meta:
        model = Payment
        fields = ["id", "order_id", "status", "transaction_id", "provider", 
                 "provider_reference", "amount", "refunded_amount", "can_refund", 
                 "is_fully_refunded", "refund_reason", "created_at", "updated_at"]
