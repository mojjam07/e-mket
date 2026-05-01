# services/order_service.py
from django.db import transaction
from orders.models import Order, OrderItem
from products.models import Product

class OrderService:

    @staticmethod
    @transaction.atomic
    def create_order(user, items_data):
        total_price = 0
        order = Order.objects.create(user=user, total_price=0)

        for item in items_data:
            product = Product.objects.select_for_update().get(id=item["product_id"])

            if product.stock < item["quantity"]:
                raise Exception("Not enough stock")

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