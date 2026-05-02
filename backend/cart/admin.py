from django.contrib import admin
from .models import Cart, CartItem


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['user', 'item_count', 'total', 'updated_at']
    readonly_fields = ['created_at', 'updated_at']
    
    def item_count(self, obj):
        return obj.item_count
    item_count.short_description = 'Items'
    
    def total(self, obj):
        return obj.total
    total.short_description = 'Total'


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ['cart', 'product', 'quantity', 'total']
    list_filter = ['cart']
    
    def total(self, obj):
        return obj.total
    total.short_description = 'Total'

