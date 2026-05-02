# products/serializers.py
from rest_framework import serializers
from .models import Product, Category, Review
from django.db.models import Avg


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug"]


class ReviewSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = Review
        fields = ["id", "product", "user", "user_username", "rating", "comment", "created_at"]
        read_only_fields = ["user", "created_at"]


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ["id", "vendor", "category", "category_name", "title", "description", 
                 "price", "stock", "is_active", "image", "created_at", "updated_at",
                 "average_rating", "review_count"]
        read_only_fields = ["vendor", "created_at", "updated_at"]

    def get_average_rating(self, obj):
        result = obj.reviews.aggregate(avg=Avg('rating'))
        return round(result['avg'], 1) if result['avg'] else None

    def get_review_count(self, obj):
        return obj.reviews.count()


class ProductCreateSerializer(serializers.ModelSerializer):
    """Serializer for vendor to create/edit products"""
    class Meta:
        model = Product
        fields = ["category", "title", "description", "price", "stock", "is_active", "image"]
