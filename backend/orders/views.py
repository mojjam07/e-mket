# orders/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from services.order_service import OrderService

class CreateOrderView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        order = OrderService.create_order(
            user=request.user,
            items_data=request.data.get("items")
        )
        return Response({"order_id": order.id})
