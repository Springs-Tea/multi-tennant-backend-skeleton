"""Pytest configuration and fixtures."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.tenants.models import Invite, Tenant, TenantUser

User = get_user_model()


@pytest.fixture
def api_client():
    """Return API client instance."""
    return APIClient()


@pytest.fixture
def user(db):
    """Create a regular user."""
    return User.objects.create_user(
        email='user@example.com',
        username='testuser',
        password='testpass123',
        first_name='Test',
        last_name='User'
    )


@pytest.fixture
def user2(db):
    """Create a second user."""
    return User.objects.create_user(
        email='user2@example.com',
        username='testuser2',
        password='testpass123',
        first_name='Test2',
        last_name='User2'
    )


@pytest.fixture
def superadmin(db):
    """Create a superadmin user."""
    return User.objects.create_user(
        email='superadmin@example.com',
        username='superadmin',
        password='testpass123',
        is_superadmin=True
    )


@pytest.fixture
def tenant(db):
    """Create a tenant."""
    return Tenant.objects.create(
        name='Test Organization',
        slug='test-org'
    )


@pytest.fixture
def tenant2(db):
    """Create a second tenant."""
    return Tenant.objects.create(
        name='Another Organization',
        slug='another-org'
    )


@pytest.fixture
def tenant_owner(db, tenant, user):
    """Create tenant owner membership."""
    return TenantUser.objects.create(
        tenant=tenant,
        user=user,
        role=TenantUser.Role.OWNER
    )


@pytest.fixture
def tenant_admin(db, tenant, user2):
    """Create tenant admin membership."""
    return TenantUser.objects.create(
        tenant=tenant,
        user=user2,
        role=TenantUser.Role.ADMIN
    )


@pytest.fixture
def tenant_member(db, tenant, user2):
    """Create tenant member membership."""
    return TenantUser.objects.create(
        tenant=tenant,
        user=user2,
        role=TenantUser.Role.MEMBER
    )


@pytest.fixture
def auth_client(api_client, user):
    """Return authenticated API client."""
    refresh = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')
    api_client._token = str(refresh.access_token)
    return api_client


@pytest.fixture
def auth_client_with_tenant(api_client, user, tenant, tenant_owner):
    """Return authenticated API client with tenant header."""
    refresh = RefreshToken.for_user(user)
    api_client.credentials(
        HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}',
        HTTP_X_TENANT_ID=str(tenant.id)
    )
    return api_client


@pytest.fixture
def invite(db, tenant, user):
    """Create a pending invite."""
    return Invite.objects.create(
        tenant=tenant,
        email='invited@example.com',
        role=TenantUser.Role.MEMBER,
        invited_by=user
    )
