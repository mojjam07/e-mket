from django.contrib import admin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['order', 'status', 'provider', 'amount', 'transaction_id', 'created_at']
    list_filter = ['status', 'provider', 'created_at']
    search_fields = ['order__id', 'transaction_id', 'provider_reference']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Payment Info', {
            'fields': ('order', 'status', 'provider', 'amount', 'transaction_id', 
                      'provider_reference', 'refunded_amount', 'refund_reason')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('order__user')

