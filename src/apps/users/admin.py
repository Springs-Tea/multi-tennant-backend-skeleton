"""User admin configuration."""
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

User = get_user_model()


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin for custom User model."""
    list_display = ['email', 'username', 'is_staff', 'is_superadmin', 'created_at']
    list_filter = ['is_staff', 'is_superadmin', 'is_active']
    search_fields = ['email', 'username', 'first_name', 'last_name']
    ordering = ['-created_at']

    fieldsets = BaseUserAdmin.fieldsets + (
        ('Multi-Tenant', {'fields': ('is_superadmin',)}),
    )
