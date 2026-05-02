# orders/serializers.py
from rest_framework import serializers
from .models import Order, OrderItem, OrderStatusHistory


class OrderItemSerializer(serializers.ModelSerializer):
    product_id = serializers.IntegerField(source="product.id")
    product_title = serializers.CharField(source="product.title", read_only=True)
    product_image = serializers.ImageField(source="product.image", read_only=True)
    price_at_purchase = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    subtotal = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = [
            "product_id", "product_title", "product_image", 
            "quantity", "price_at_purchase", "subtotal"
        ]

    def get_subtotal(self, obj):
        return float(obj.price_at_purchase * obj.quantity)


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)
    is_cancellable = serializers.BooleanField(read_only=True)

    class Meta:
        model = Order
        fields = [
            "id", "user", "user_email", "status", "total_price", 
            "created_at", "updated_at", "cancel_reason", "items",
            "is_cancellable",
            # Shipping info
            "shipping_name", "shipping_address", "shipping_city",
            "shipping_state", "shipping_country", "shipping_postal_code",
            "shipping_phone",
            # Tracking
            "tracking_number", "tracking_carrier", "shipped_at", "delivered_at",
            # Notes
            "notes", "admin_notes"
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]


class CreateOrderSerializer(serializers.Serializer):
    items = serializers.ListField(
        min_length=1,
        help_text="List of items with product_id and quantity"
    )
    # Optional shipping information
    shipping_name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    shipping_address = serializers.CharField(required=False, allow_blank=True)
    shipping_city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    shipping_state = serializers.CharField(max_length=100, required=False, allow_blank=True)
    shipping_country = serializers.CharField(max_length=100, required=False, allow_blank=True)
    shipping_postal_code = serializers.CharField(max_length=20, required=False, allow_blank=True)
    shipping_phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)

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


class OrderStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[
        ("processing", "Processing"),
        ("shipped", "Shipped"),
        ("delivered", "Delivered"),
    ])
    tracking_number = serializers.CharField(max_length=100, required=False, allow_blank=True)
    tracking_carrier = serializers.CharField(max_length=100, required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)


class OrderCancelSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True)


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    changed_by_username = serializers.CharField(source="changed_by.username", read_only=True)

    class Meta:
        model = OrderStatusHistory
        fields = ["id", "status", "changed_by_username", "reason", "created_at"]
