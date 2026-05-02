# users/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    is_vendor = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    
    # Email verification tokens
    email_verification_token = models.CharField(max_length=64, blank=True, null=True)
    email_verification_sent_at = models.DateTimeField(blank=True, null=True)
    
    # Password reset tokens
    password_reset_token = models.CharField(max_length=64, blank=True, null=True)
    password_reset_sent_at = models.DateTimeField(blank=True, null=True)
    
    # Profile fields
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    state = models.CharField(max_length=100, blank=True, null=True)
    country = models.CharField(max_length=100, blank=True, null=True)
    postal_code = models.CharField(max_length=20, blank=True, null=True)
    
    def generate_email_verification_token(self):
        """Generate and store email verification token"""
        import secrets
        token = secrets.token_urlsafe(32)
        self.email_verification_token = token
        self.email_verification_sent_at = timezone.now()
        self.save()
        return token
    
    def generate_password_reset_token(self):
        """Generate and store password reset token"""
        import secrets
        token = secrets.token_urlsafe(32)
        self.password_reset_token = token
        self.password_reset_sent_at = timezone.now()
        self.save()
        return token
    
    def is_password_reset_token_valid(self, token, max_age_hours=1):
        """Check if password reset token is valid and not expired"""
        if not self.password_reset_token or self.password_reset_token != token:
            return False
        if not self.password_reset_sent_at:
            return False
        # Check if token is expired
        from django.utils import timezone
        expiry = self.password_reset_sent_at + timezone.timedelta(hours=max_age_hours)
        return timezone.now() < expiry
    
    def is_email_verification_token_valid(self, token, max_age_hours=24):
        """Check if email verification token is valid and not expired"""
        if not self.email_verification_token or self.email_verification_token != token:
            return False
        if not self.email_verification_sent_at:
            return False
        # Check if token is expired
        from django.utils import timezone
        expiry = self.email_verification_sent_at + timezone.timedelta(hours=max_age_hours)
        return timezone.now() < expiry
    
    def clear_password_reset_token(self):
        """Clear password reset token after use"""
        self.password_reset_token = None
        self.password_reset_sent_at = None
        self.save()
    
    def clear_email_verification_token(self):
        """Clear email verification token after use"""
        self.email_verification_token = None
        self.email_verification_sent_at = None
        self.save()
