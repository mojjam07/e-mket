# orders/views.py
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .serializers import CreateOrderSerializer
from services.order_service import OrderService

class CreateOrderView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order = OrderService.create_order(
            user=request.user,
            items_data=serializer.validated_data["items"]
        )

        return Response({
            "order_id": order.id,
            "total": order.total_price
        })
