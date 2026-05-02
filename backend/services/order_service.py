# services/order_service.py
from django.db import transaction
from orders.models import Order, OrderItem
from products.models import Product


class OrderService:

    VALID_TRANSITIONS = {
        "pending": ["paid", "cancelled"],
        "paid": ["shipped", "cancelled"],
        "shipped": ["delivered"],
        "delivered": [],
        "cancelled": [],
    }

    @staticmethod
    @transaction.atomic
    def create_order(user, items_data):
        """Create a new order with items. Returns the Order object."""
        total_price = 0
        order = Order.objects.create(user=user, total_price=0)

        for item in items_data:
            product = Product.objects.select_for_update().get(id=item["product_id"])

            if product.stock < item["quantity"]:
                raise Exception(f"Not enough stock for {product.title}")

            product.stock -= item["quantity"]
            product.save()

            price = product.price * item["quantity"]
            total_price += price

            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=item["quantity"],
                price_at_purchase=product.price
            )

        order.total_price = total_price
        order.save()

        return order

    @staticmethod
    def update_status(order, new_status):
        """Update order status with validation."""
        if new_status not in OrderService.VALID_TRANSITIONS.get(order.status, []):
            raise Exception(f"Invalid status transition from {order.status} to {new_status}")

        order.status = new_status
        order.save()
        return order

    @staticmethod
    def cancel_order(order, reason=None):
        """Cancel an order and restore stock."""
        if order.status not in ["pending", "paid"]:
            raise Exception("Only pending or paid orders can be cancelled")

        # Restore stock for each item
        for item in order.items.all():
            product = item.product
            product.stock += item.quantity
            product.save()

        order.status = "cancelled"
        if reason:
            order.cancel_reason = reason
        order.save()
        return order
