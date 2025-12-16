"""Tenant admin configuration."""
from django.contrib import admin

from .models import Invite, Tenant, TenantUser


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    """Admin for Tenant model."""
    list_display = ['name', 'slug', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'slug']
    ordering = ['-created_at']


@admin.register(TenantUser)
class TenantUserAdmin(admin.ModelAdmin):
    """Admin for TenantUser model."""
    list_display = ['user', 'tenant', 'role', 'created_at']
    list_filter = ['role', 'tenant', 'created_at']
    search_fields = ['user__email', 'tenant__name']
    ordering = ['-created_at']


@admin.register(Invite)
class InviteAdmin(admin.ModelAdmin):
    """Admin for Invite model."""
    list_display = ['email', 'tenant', 'role', 'status', 'expires_at', 'created_at']
    list_filter = ['status', 'role', 'tenant', 'created_at']
    search_fields = ['email', 'tenant__name']
    ordering = ['-created_at']
    readonly_fields = ['token']
