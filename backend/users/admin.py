from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'is_vendor', 'is_verified', 'is_staff', 'date_joined']
    list_filter = ['is_vendor', 'is_verified', 'is_staff', 'is_active', 'is_superuser']
    search_fields = ['username', 'email', 'first_name', 'last_name', 'phone']
    readonly_fields = ['date_joined']
    
    fieldsets = UserAdmin.fieldsets + (
        ('Vendor Info', {
            'fields': ('is_vendor', 'is_verified')
        }),
        ('Profile Info', {
            'fields': ('phone', 'address', 'city', 'state', 'country', 'postal_code')
        }),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Vendor Info', {
            'fields': ('is_vendor', 'is_verified', 'phone')
        }),
    )

