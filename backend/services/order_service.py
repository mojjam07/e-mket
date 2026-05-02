# services/order_service.py
from django.db import transaction
from django.utils import timezone
from orders.models import Order, OrderItem, OrderStatusHistory
from products.models import Product


class OrderService:

    VALID_TRANSITIONS = {
        "pending": ["paid", "processing", "cancelled"],
        "paid": ["processing", "cancelled"],
        "processing": ["shipped", "cancelled"],
        "shipped": ["delivered"],
        "delivered": [],
        "cancelled": [],
    }

    @staticmethod
    @transaction.atomic
    def create_order(user, items_data, shipping_info=None):
        """Create a new order with items. Returns the Order object."""
        total_price = 0
        order = Order.objects.create(user=user, total_price=0)

        # Add shipping info if provided
        if shipping_info:
            order.shipping_name = shipping_info.get('shipping_name')
            order.shipping_address = shipping_info.get('shipping_address')
            order.shipping_city = shipping_info.get('shipping_city')
            order.shipping_state = shipping_info.get('shipping_state')
            order.shipping_country = shipping_info.get('shipping_country')
            order.shipping_postal_code = shipping_info.get('shipping_postal_code')
            order.shipping_phone = shipping_info.get('shipping_phone')
            order.notes = shipping_info.get('notes')

        for item in items_data:
            product = Product.objects.select_for_update().get(id=item["product_id"])

            if not product.is_active:
                raise Exception(f"Product {product.title} is no longer available")
            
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

        # Create status history entry
        OrderStatusHistory.objects.create(
            order=order,
            status=order.status,
            changed_by=user,
            reason="Order created"
        )

        return order

    @staticmethod
    def update_status(order, new_status, changed_by=None, tracking_info=None):
        """Update order status with validation."""
        if new_status not in OrderService.VALID_TRANSITIONS.get(order.status, []):
            raise Exception(f"Invalid status transition from {order.status} to {new_status}")

        old_status = order.status
        order.status = new_status
        
        # Handle tracking info for shipped orders
        if tracking_info:
            if tracking_info.get('tracking_number'):
                order.tracking_number = tracking_info['tracking_number']
            if tracking_info.get('tracking_carrier'):
                order.tracking_carrier = tracking_info['tracking_carrier']
        
        # Set timestamps
        if new_status == "shipped":
            order.shipped_at = timezone.now()
        elif new_status == "delivered":
            order.delivered_at = timezone.now()
        
        order.save()
        
        # Create status history entry
        OrderStatusHistory.objects.create(
            order=order,
            status=new_status,
            changed_by=changed_by,
            reason=tracking_info.get('notes') if tracking_info else None
        )
        
        return order

    @staticmethod
    def cancel_order(order, reason=None, cancelled_by=None):
        """Cancel an order and restore stock."""
        if not order.is_cancellable:
            raise Exception("This order cannot be cancelled")

        # Restore stock for each item
        for item in order.items.all():
            product = item.product
            product.stock += item.quantity
            product.save()

        order.status = "cancelled"
        if reason:
            order.cancel_reason = reason
        order.save()
        
        # Create status history entry
        OrderStatusHistory.objects.create(
            order=order,
            status="cancelled",
            changed_by=cancelled_by,
            reason=reason
        )
        
        return order

    @staticmethod
    def add_tracking(order, tracking_number, carrier, updated_by=None):
        """Add tracking information to an order"""
        if order.status not in ["paid", "processing", "shipped"]:
            raise Exception("Cannot add tracking to this order status")
        
        order.tracking_number = tracking_number
        order.tracking_carrier = carrier
        
        if order.status == "paid" or order.status == "processing":
            order.status = "shipped"
            order.shipped_at = timezone.now()
        
        order.save()
        
        # Create status history entry
        OrderStatusHistory.objects.create(
            order=order,
            status=order.status,
            changed_by=updated_by,
            reason=f"Tracking added: {carrier} - {tracking_number}"
        )
        
        return order
