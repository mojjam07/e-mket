from django.contrib import admin
from .models import Order, OrderItem, OrderStatusHistory


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['price_at_purchase']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'status', 'total_price', 'created_at', 'tracking_number']
    list_filter = ['status', 'created_at']
    search_fields = ['id', 'user__username', 'user__email', 'shipping_name']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [OrderItemInline]
    fieldsets = (
        ('Order Info', {
            'fields': ('user', 'status', 'total_price', 'notes', 'admin_notes')
        }),
        ('Shipping', {
            'fields': ('shipping_name', 'shipping_address', 'shipping_city', 'shipping_state',
                      'shipping_country', 'shipping_postal_code', 'shipping_phone')
        }),
        ('Tracking', {
            'fields': ('tracking_number', 'tracking_carrier', 'shipped_at', 'delivered_at')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    actions = ['mark_as_shipped', 'mark_as_delivered', 'cancel_selected']
    
    def mark_as_shipped(self, request, queryset):
        queryset.update(status='shipped')
    mark_as_shipped.short_description = "Mark selected orders as shipped"
    
    def mark_as_delivered(self, request, queryset):
        queryset.update(status='delivered')
    mark_as_delivered.short_description = "Mark selected orders as delivered"
    
    def cancel_selected(self, request, queryset):
        queryset.update(status='cancelled')
    cancel_selected.short_description = "Cancel selected orders"


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'product', 'quantity', 'subtotal']
    list_filter = ['order']
    
    def subtotal(self, obj):
        return obj.subtotal
    subtotal.short_description = 'Subtotal'


@admin.register(OrderStatusHistory)
class OrderStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ['order', 'status', 'changed_by', 'created_at']
    list_filter = ['status', 'created_at']
    readonly_fields = ['created_at']

