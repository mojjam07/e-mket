# core/permissions.py

from rest_framework.permissions import BasePermission

class IsVendor(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_vendor


class IsOwnerVendor(BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.vendor.user == request.user


class IsBuyer(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and not request.user.is_vendor