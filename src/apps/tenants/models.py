"""Tenant models - core multi-tenancy implementation."""
import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


class Tenant(models.Model):
    """
    Organization/Workspace model.
    All tenant-scoped resources reference this model.
    Using row-level isolation with tenant_id foreign key approach.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tenants'
        verbose_name = 'Tenant'
        verbose_name_plural = 'Tenants'

    def __str__(self):
        return self.name


class TenantUser(models.Model):
    """
    Many-to-many relationship between User and Tenant with role.
    A user can belong to multiple tenants with different roles.
    """
    class Role(models.TextChoices):
        OWNER = 'owner', 'Owner'
        ADMIN = 'admin', 'Admin'
        MEMBER = 'member', 'Member'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name='tenant_users'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='tenant_memberships'
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.MEMBER
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tenant_users'
        verbose_name = 'Tenant User'
        verbose_name_plural = 'Tenant Users'
        unique_together = ['tenant', 'user']

    def __str__(self):
        return f'{self.user.email} - {self.tenant.name} ({self.role})'


def get_invite_expiry():
    """Get default invite expiry datetime."""
    hours = getattr(settings, 'INVITE_TOKEN_EXPIRY_HOURS', 72)
    return timezone.now() + timedelta(hours=hours)


class Invite(models.Model):
    """
    Invitation to join a tenant.
    Contains email token for accepting invite.
    """
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        ACCEPTED = 'accepted', 'Accepted'
        EXPIRED = 'expired', 'Expired'
        CANCELLED = 'cancelled', 'Cancelled'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name='invites'
    )
    email = models.EmailField()
    token = models.CharField(max_length=64, unique=True, editable=False)
    role = models.CharField(
        max_length=20,
        choices=TenantUser.Role.choices,
        default=TenantUser.Role.MEMBER
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='sent_invites'
    )
    expires_at = models.DateTimeField(default=get_invite_expiry)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'invites'
        verbose_name = 'Invite'
        verbose_name_plural = 'Invites'

    def save(self, *args, **kwargs):
        if not self.token:
            self.token = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)

    def is_valid(self):
        """Check if invite is still valid."""
        return (
            self.status == self.Status.PENDING
            and self.expires_at > timezone.now()
        )

    def __str__(self):
        return f'Invite: {self.email} to {self.tenant.name}'
