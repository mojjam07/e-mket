# orders/serializers.py
from rest_framework import serializers
from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    product_id = serializers.IntegerField(source="product.id")
    product_title = serializers.CharField(source="product.title", read_only=True)
    price_at_purchase = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ["product_id", "product_title", "quantity", "price_at_purchase"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = ["id", "status", "total_price", "created_at", "cancel_reason", "items"]


class CreateOrderSerializer(serializers.Serializer):
    items = serializers.ListField(
        min_length=1,
        help_text="List of items with product_id and quantity"
    )

    def validate_items(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Items must be a list")

        for item in value:
            if not isinstance(item, dict):
                raise serializers.ValidationError("Each item must be a dictionary")
            if "product_id" not in item or "quantity" not in item:
                raise serializers.ValidationError("Each item must have product_id and quantity")
            if not isinstance(item.get("product_id"), int) or not isinstance(item.get("quantity"), int):
                raise serializers.ValidationError("product_id and quantity must be integers")
            if item.get("quantity", 0) < 1:
                raise serializers.ValidationError("quantity must be at least 1")

        return value
