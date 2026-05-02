# orders/views.py
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from .serializers import CreateOrderSerializer, OrderSerializer
from .models import Order
from services.order_service import OrderService


class CreateOrderView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            order = OrderService.create_order(
                user=request.user,
                items_data=serializer.validated_data["items"]
            )
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response({
            "order_id": order.id,
            "total": order.total_price
        }, status=status.HTTP_201_CREATED)


class OrderListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = Order.objects.filter(user=request.user).order_by("-created_at")
        serializer = OrderSerializer(orders, many=True)
        return Response(serializer.data)


class OrderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, order_id):
        order = get_object_or_404(Order, id=order_id, user=request.user)
        serializer = OrderSerializer(order)
        return Response(serializer.data)

    def post(self, request, order_id):
        """Cancel an order"""
        order = get_object_or_404(Order, id=order_id, user=request.user)
        reason = request.data.get("reason", "")

        try:
            order = OrderService.cancel_order(order, reason=reason)
            return Response({"message": "Order cancelled", "order_id": order.id})
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class UpdateOrderStatusView(APIView):
    """Update order status (for vendors/admins to mark orders as shipped/delivered)"""
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        order = get_object_or_404(Order, id=order_id)
        
        # Check if user is the seller or admin
        from products.models import Product
        from vendors.models import Vendor
        
        user_products = Product.objects.filter(vendor__user=request.user)
        is_seller = user_products.filter(id__in=order.items.values_list('product_id', flat=True)).exists()
        is_admin = request.user.is_staff
        
        if not is_seller and not is_admin:
            return Response(
                {"error": "You don't have permission to update this order"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        new_status = request.data.get("status")
        if new_status not in ["shipped", "delivered"]:
            return Response(
                {"error": "Invalid status. Use 'shipped' or 'delivered'"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            order = OrderService.update_status(order, new_status)
            return Response({
                "message": f"Order status updated to {new_status}",
                "order_id": order.id,
                "status": order.status
            })
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
