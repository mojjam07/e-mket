# payments/models.py
from django.db import models
from orders.models import Order


class Payment(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("success", "Success"),
        ("failed", "Failed"),
        ("refunded", "Refunded"),
    ]

    order = models.OneToOneField(Order, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    transaction_id = models.CharField(max_length=255, blank=True, null=True)
    provider = models.CharField(max_length=100)
    provider_reference = models.CharField(max_length=255, blank=True, null=True)  # PayStack reference
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    refunded_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    refund_reason = models.TextField(blank=True, null=True)
    refund_date = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Payment {self.id} - {self.status}"

    @property
    def can_refund(self):
        """Check if payment can be refunded"""
        return self.status == "success" and self.refunded_amount < self.amount

    @property
    def is_fully_refunded(self):
        """Check if payment is fully refunded"""
        return self.status == "refunded" or self.refunded_amount >= self.amount
