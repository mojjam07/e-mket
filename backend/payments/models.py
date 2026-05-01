# payments/models.py
from django.db import models
from orders.models import Order

class Payment(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("success", "Success"),
        ("failed", "Failed"),
    ]

    order = models.OneToOneField(Order, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    transaction_id = models.CharField(max_length=255, blank=True, null=True)
    provider = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
