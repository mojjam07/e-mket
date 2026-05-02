# vendors/views.py
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from core.permissions import IsVendor
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.db.models import Sum, Count, Q, F
from .models import Vendor
from .serializers import VendorSerializer
from orders.models import Order, OrderItem
from orders.serializers import OrderSerializer
from products.models import Product
from products.serializers import ProductSerializer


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


class VendorProductsView(APIView):
    """Manage vendor's own products"""
    permission_classes = [IsAuthenticated, IsVendor]

    def get(self, request):
        """List vendor's products"""
        vendor = get_object_or_404(Vendor, user=request.user)
        products = Product.objects.filter(vendor=vendor)
        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data)

    def post(self, request):
        """Create a new product"""
        vendor = get_object_or_404(Vendor, user=request.user)
        
        serializer = ProductSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(vendor=vendor)
        
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class VendorProductDetailView(APIView):
    """Manage single product"""
    permission_classes = [IsAuthenticated, IsVendor]

    def get_object(self, request, product_id):
        vendor = get_object_or_404(Vendor, user=request.user)
        product = get_object_or_404(Product, id=product_id, vendor=vendor)
        return product

    def get(self, request, product_id):
        product = self.get_object(request, product_id)
        serializer = ProductSerializer(product)
        return Response(serializer.data)

    def put(self, request, product_id):
        product = self.get_object(request, product_id)
        serializer = ProductSerializer(product, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, product_id):
        product = self.get_object(request, product_id)
        product.delete()
        return Response({"message": "Product deleted"})


class VendorListView(APIView):
    """List all vendors (admin only)"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        vendors = Vendor.objects.all().select_related('user')
        return Response(VendorSerializer(vendors, many=True).data)


class VendorVerifyView(APIView):
    """Verify a vendor (admin only)"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def post(self, request, vendor_id):
        vendor = get_object_or_404(Vendor, id=vendor_id)
        vendor.is_verified = True
        vendor.save()
        return Response({
            "message": f"Vendor {vendor.store_name} verified",
            "vendor_id": vendor.id
        })

    def delete(self, request, vendor_id):
        """Unverify a vendor"""
        vendor = get_object_or_404(Vendor, id=vendor_id)
        vendor.is_verified = False
        vendor.save()
        return Response({
            "message": f"Vendor {vendor.store_name} verification revoked",
            "vendor_id": vendor.id
        })


# =================== ADMIN PLATFORM MANAGEMENT ===================

class AdminPlatformStatsView(APIView):
    """Get platform-wide statistics (admin only)"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        from users.models import User
        from django.db.models import Sum, Count, F, Q
        
        # User stats
        total_users = User.objects.count()
        total_vendors = Vendor.objects.count()
        verified_vendors = Vendor.objects.filter(is_verified=True).count()
        
        # Order stats
        total_orders = Order.objects.count()
        total_revenue = Order.objects.filter(
            status__in=['paid', 'shipped', 'delivered']
        ).aggregate(total=Sum('total_price'))['total'] or 0
        
        # Pending vendors
        pending_vendors = Vendor.objects.filter(is_verified=False).count()
        
        # Recent orders
        recent_orders = Order.objects.order_by('-created_at')[:10]
        
        return Response({
            "stats": {
                "total_users": total_users,
                "total_vendors": total_vendors,
                "verified_vendors": verified_vendors,
                "pending_vendors": pending_vendors,
                "total_orders": total_orders,
                "total_revenue": float(total_revenue),
            },
            "recent_orders": [
                {
                    "order_id": order.id,
                    "user": order.user.username,
                    "status": order.status,
                    "total": float(order.total_price),
                    "date": order.created_at,
                }
                for order in recent_orders
            ]
        })


class AdminOrderManagementView(APIView):
    """Admin order management"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request):
        """List all orders"""
        orders = Order.objects.all().select_related('user').order_by('-created_at')
        return Response(OrderSerializer(orders, many=True).data)

    def post(self, request):
        """Admin can update order status without validation"""
        order_id = request.data.get("order_id")
        new_status = request.data.get("status")
        
        order = get_object_or_404(Order, id=order_id)
        order.status = new_status
        order.save()
        
        return Response({
            "message": f"Order {order_id} status updated to {new_status}",
            "order_id": order.id
        })
