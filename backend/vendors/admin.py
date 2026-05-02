from django.contrib import admin
from .models import Vendor


@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = ['store_name', 'user', 'is_verified', 'total_earnings', 'pending_payout', 'total_orders']
    list_filter = ['is_verified']
    search_fields = ['store_name', 'user__username', 'user__email']
    readonly_fields = ['total_earnings', 'pending_payout', 'total_orders']
    
    fieldsets = (
        ('Store Info', {
            'fields': ('user', 'store_name', 'store_description', 'store_logo', 'store_banner')
        }),
        ('Verification', {
            'fields': ('is_verified',)
        }),
        ('Payout Settings', {
            'fields': ('bank_name', 'bank_account_number', 'bank_account_name', 'payout_email', 'commission_rate')
        }),
        ('Earnings', {
            'fields': ('total_earnings', 'pending_payout', 'total_orders'),
            'classes': ('collapse',)
        }),
    )

