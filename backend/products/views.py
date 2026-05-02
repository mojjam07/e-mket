# products/views.py
from rest_framework.viewsets import ModelViewSet
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticatedOrReadOnly, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.exceptions import NotFound
from django.shortcuts import get_object_or_404
from django.db.models import Avg, Count

from .models import Product, Category, Review
from .serializers import ProductSerializer, CategorySerializer, ReviewSerializer, ProductCreateSerializer
from vendors.models import Vendor
from core.permissions import IsVendor, IsOwnerVendor


class ProductViewSet(ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["price", "vendor", "category", "is_active"]
    search_fields = ["title", "description"]
    ordering_fields = ["price", "created_at"]
    ordering = ["-created_at"]

    def get_serializer_class(self):
        if self.action in ["create", "update", "partial_update"]:
            return ProductCreateSerializer
        return ProductSerializer

    def get_permissions(self):
        if self.action == "create":
            return [IsVendor()]
        elif self.action in ["update", "partial_update", "destroy"]:
            return [IsOwnerVendor()]
        return [IsAuthenticatedOrReadOnly()]

    def perform_create(self, serializer):
        try:
            vendor = Vendor.objects.get(user=self.request.user)
        except Vendor.DoesNotExist:
            raise NotFound("You must create a vendor profile first")
        serializer.save(vendor=vendor)


class CategoryViewSet(ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]


class ReviewViewSet(ModelViewSet):
    """Reviews for products"""
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["product", "rating"]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def get_queryset(self):
        queryset = super().get_queryset()
        # Filter by product if provided
        product_id = self.request.query_params.get('product')
        if product_id:
            queryset = queryset.filter(product_id=product_id)
        return queryset


class ProductReviewsView(APIView):
    """Get reviews for a specific product"""
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, product_id):
        product = get_object_or_404(Product, id=product_id)
        reviews = Review.objects.filter(product=product).order_by('-created_at')
        serializer = ReviewSerializer(reviews, many=True)
        
        # Also return aggregated rating
        stats = reviews.aggregate(avg_rating=Avg('rating'), count=Count('id'))
        
        return Response({
            "reviews": serializer.data,
            "average_rating": round(stats['avg_rating'], 1) if stats['avg_rating'] else None,
            "total_reviews": stats['count']
        })
