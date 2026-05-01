# vendors/views.py
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Vendor
from .serializers import VendorSerializer

class CreateVendorView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        vendor = Vendor.objects.create(
            user=request.user,
            store_name=request.data.get("store_name")
        )

        request.user.is_vendor = True
        request.user.save()

        return Response(VendorSerializer(vendor).data)
