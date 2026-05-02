# vendors/views.py
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from core.permissions import IsVendor
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.db.models import Sum, Count, Q
from .models import Vendor
from .serializers import VendorSerializer
from orders.models import Order, OrderItem
from products.models import Product


class CreateVendorView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Check if user is already a vendor
        if Vendor.objects.filter(user=request.user).exists():
            return Response(
                {"error": "User is already a vendor"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not request.data.get("store_name"):
            return Response(
                {"error": "store_name is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        vendor = Vendor.objects.create(
            user=request.user,
            store_name=request.data.get("store_name")
        )

        request.user.is_vendor = True
        request.user.save()

        return Response(VendorSerializer(vendor).data)


class VendorDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsVendor]

    def get(self, request):
        vendor = get_object_or_404(Vendor, user=request.user)

        # Get vendor's products
        products = Product.objects.filter(vendor=vendor)
        product_count = products.count()

# Get vendor's order items (products they sold)
        order_items = OrderItem.objects.filter(product__vendor=vendor)
        order_items = order_items.select_related('order')

        # Calculate stats - multiply sum of price*quantity
        from django.db.models import F
        total_sales = order_items.annotate(
            item_total=F('price_at_purchase') * F('quantity')
        ).aggregate(total=Sum('item_total'))['total'] or 0

        total_orders = Order.objects.filter(
            items__product__vendor=vendor
        ).distinct().count()

        recent_orders = order_items.order_by('-order__created_at')[:10]

        return Response({
            "vendor": VendorSerializer(vendor).data,
            "stats": {
                "total_products": product_count,
                "total_orders": total_orders,
                "total_sales": float(total_sales),
            },
            "recent_orders": [
                {
                    "order_id": item.order.id,
                    "product": item.product.title,
                    "quantity": item.quantity,
                    "price": float(item.price_at_purchase),
                    "status": item.order.status,
                    "date": item.order.created_at,
                }
                for item in recent_orders
            ]
        })
