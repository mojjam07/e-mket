# vendors/models.py
from django.conf import settings
from django.db import models
from django.utils import timezone

User = settings.AUTH_USER_MODEL


class Vendor(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="vendor")
    store_name = models.CharField(max_length=255)
    store_description = models.TextField(blank=True, null=True)
    store_logo = models.ImageField(upload_to='vendors/logos/', blank=True, null=True)
    store_banner = models.ImageField(upload_to='vendors/banners/', blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    verified_at = models.DateTimeField(blank=True, null=True)
    
    # Payout settings
    bank_name = models.CharField(max_length=100, blank=True, null=True)
    bank_account_number = models.CharField(max_length=20, blank=True, null=True)
    bank_account_name = models.CharField(max_length=100, blank=True, null=True)
    payout_email = models.EmailField(blank=True, null=True)
    
    # Earnings tracking
    total_earnings = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    pending_payout = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_orders = models.IntegerField(default=0)
    
    # Commission rate (e.g., 0.10 = 10% platform fee)
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.10)

    class Meta:
        ordering = ['-id']
        indexes = [
            models.Index(fields=['is_verified']),
            models.Index(fields=['user']),
        ]

    def __str__(self):
        return self.store_name
    
    @property
    def available_balance(self):
        """Pending balance available for payout"""
        return self.pending_payout
    
    @property
    def total_sales(self):
        """Total revenue from orders"""
        return self.total_earnings
    
    def verify(self):
        """Mark vendor as verified"""
        self.is_verified = True
        self.verified_at = timezone.now()
        self.save()
    
    def unverify(self):
        """Remove vendor verification"""
        self.is_verified = False
        self.verified_at = None
        self.save()
    
    def add_earnings(self, amount, order=None):
        """Add earnings from an order"""
        from decimal import Decimal
        self.total_earnings += Decimal(str(amount))
        
        # Calculate vendor's share after commission
        vendor_share = Decimal(str(amount)) * (1 - self.commission_rate)
        self.pending_payout += vendor_share
        
        if order:
            self.total_orders += 1
        
        self.save()
    
    def request_payout(self, amount=None):
        """Request a payout"""
        from decimal import Decimal
        if amount is None:
            amount = self.pending_payout
        
        if Decimal(str(amount)) > self.pending_payout:
            raise Exception("Insufficient balance for payout")
        
        # Create payout request (would be handled by a separate Payout model)
        self.pending_payout -= Decimal(str(amount))
        self.save()
        
        return amount
    
    def get_commission_rate_display(self):
        """Display commission rate as percentage"""
        return f"{float(self.commission_rate) * 100}%"
