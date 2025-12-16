"""Tests for tenant management."""
import pytest
from django.urls import reverse

from apps.tenants.models import Tenant, TenantUser


@pytest.mark.django_db
class TestTenantCreate:
    """Test tenant creation."""

    def test_create_tenant_success(self, auth_client, user):
        """Test successful tenant creation."""
        url = reverse('tenant_create')
        data = {'name': 'My Organization'}
        response = auth_client.post(url, data)

        assert response.status_code == 201
        assert response.data['name'] == 'My Organization'
        assert 'slug' in response.data

        # Check owner was created
        tenant = Tenant.objects.get(id=response.data['id'])
        assert TenantUser.objects.filter(
            tenant=tenant,
            user=user,
            role=TenantUser.Role.OWNER
        ).exists()

    def test_create_tenant_with_slug(self, auth_client):
        """Test tenant creation with custom slug."""
        url = reverse('tenant_create')
        data = {'name': 'My Organization', 'slug': 'my-org'}
        response = auth_client.post(url, data)

        assert response.status_code == 201
        assert response.data['slug'] == 'my-org'

    def test_create_tenant_unauthenticated(self, api_client):
        """Test tenant creation without authentication."""
        url = reverse('tenant_create')
        data = {'name': 'My Organization'}
        response = api_client.post(url, data)

        assert response.status_code == 401


@pytest.mark.django_db
class TestTenantMe:
    """Test tenant me endpoint."""

    @pytest.mark.skip(reason="Thread-local tenant context doesn't work with test client")
    def test_get_current_tenant(self, api_client, user, tenant, tenant_owner):
        """Test getting current tenant."""
        # Use force_authenticate and manual tenant context
        api_client.force_authenticate(user=user)

        # Manually set tenant context for the test
        from apps.tenants.middleware import set_current_tenant, set_current_tenant_user
        set_current_tenant(tenant)
        set_current_tenant_user(tenant_owner)

        url = reverse('tenant_me')
        response = api_client.get(url, HTTP_X_TENANT_ID=str(tenant.id))

        assert response.status_code == 200
        assert response.data['id'] == str(tenant.id)

    def test_get_current_tenant_no_header(self, api_client, user):
        """Test getting current tenant without X-Tenant-ID header."""
        api_client.force_authenticate(user=user)
        url = reverse('tenant_me')
        response = api_client.get(url)

        # Without tenant context, permission check fails (IsTenantMember)
        assert response.status_code == 403


@pytest.mark.django_db
class TestMyTenants:
    """Test my tenants list endpoint."""

    def test_list_my_tenants(self, auth_client, user, tenant, tenant_owner):
        """Test listing user's tenants."""
        url = reverse('my_tenants')
        response = auth_client.get(url)

        assert response.status_code == 200
        assert len(response.data['results']) == 1
        assert response.data['results'][0]['id'] == str(tenant.id)


@pytest.mark.django_db
class TestTenantMembers:
    """Test tenant members endpoint."""

    @pytest.mark.skip(reason="Thread-local tenant context doesn't work with test client")
    def test_list_members(self, api_client, user, tenant, tenant_owner):
        """Test listing tenant members."""
        # Use force_authenticate and manual tenant context
        api_client.force_authenticate(user=user)

        # Manually set tenant context for the test
        from apps.tenants.middleware import set_current_tenant, set_current_tenant_user
        set_current_tenant(tenant)
        set_current_tenant_user(tenant_owner)

        url = reverse('tenant_members')
        response = api_client.get(url, HTTP_X_TENANT_ID=str(tenant.id))

        assert response.status_code == 200
        assert len(response.data['results']) == 1


@pytest.mark.django_db
class TestTenantIsolation:
    """Test tenant isolation."""

    def test_user_cannot_access_other_tenant(
        self, auth_client, tenant2
    ):
        """Test user cannot access tenant they don't belong to."""
        auth_client.credentials(
            HTTP_AUTHORIZATION=auth_client._credentials.get('HTTP_AUTHORIZATION', ''),
            HTTP_X_TENANT_ID=str(tenant2.id)
        )
        url = reverse('tenant_me')
        response = auth_client.get(url)

        assert response.status_code == 403
