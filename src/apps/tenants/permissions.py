"""Tenant-based permissions."""
from rest_framework import permissions

from .middleware import get_current_tenant_user
from .models import TenantUser


class IsTenantMember(permissions.BasePermission):
    """Permission to check if user is a member of the current tenant."""
    message = 'You must be a member of this tenant.'

    def has_permission(self, request, view):
        tenant_user = get_current_tenant_user()
        return tenant_user is not None or request.user.is_superadmin


class IsTenantAdmin(permissions.BasePermission):
    """Permission to check if user is admin or owner of the current tenant."""
    message = 'You must be an admin or owner of this tenant.'

    def has_permission(self, request, view):
        if request.user.is_superadmin:
            return True

        tenant_user = get_current_tenant_user()
        if tenant_user is None:
            return False

        return tenant_user.role in [TenantUser.Role.ADMIN, TenantUser.Role.OWNER]


class IsTenantOwner(permissions.BasePermission):
    """Permission to check if user is owner of the current tenant."""
    message = 'You must be the owner of this tenant.'

    def has_permission(self, request, view):
        if request.user.is_superadmin:
            return True

        tenant_user = get_current_tenant_user()
        if tenant_user is None:
            return False

        return tenant_user.role == TenantUser.Role.OWNER


class IsTenantAdminOrReadOnly(permissions.BasePermission):
    """Permission for admin/owner to modify, members to read."""
    message = 'You must be an admin or owner to modify.'

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            # Read access for all tenant members
            tenant_user = get_current_tenant_user()
            return tenant_user is not None or request.user.is_superadmin

        # Write access only for admin/owner
        if request.user.is_superadmin:
            return True

        tenant_user = get_current_tenant_user()
        if tenant_user is None:
            return False

        return tenant_user.role in [TenantUser.Role.ADMIN, TenantUser.Role.OWNER]
