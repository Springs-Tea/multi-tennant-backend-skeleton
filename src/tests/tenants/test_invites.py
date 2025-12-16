"""Tests for invite flow."""
import pytest
from django.urls import reverse
from rest_framework_simplejwt.tokens import RefreshToken

from apps.tenants.models import Invite, TenantUser


@pytest.mark.django_db
class TestInviteCreate:
    """Test invite creation."""

    @pytest.mark.skip(reason="Thread-local tenant context doesn't work with test client")
    def test_create_invite_as_owner(
        self, api_client, user, tenant, tenant_owner
    ):
        """Test creating invite as tenant owner."""
        # Use force_authenticate and manual tenant context
        api_client.force_authenticate(user=user)

        # Manually set tenant context for the test
        from apps.tenants.middleware import set_current_tenant, set_current_tenant_user
        set_current_tenant(tenant)
        set_current_tenant_user(tenant_owner)

        url = reverse('tenant_invites')
        data = {
            'email': 'newmember@example.com',
            'role': 'member'
        }
        response = api_client.post(url, data, HTTP_X_TENANT_ID=str(tenant.id))

        assert response.status_code == 201
        assert Invite.objects.filter(
            tenant=tenant,
            email='newmember@example.com'
        ).exists()

    @pytest.mark.skip(reason="Thread-local tenant context doesn't work with test client")
    def test_create_invite_duplicate_email(
        self, api_client, user, tenant, tenant_owner, invite
    ):
        """Test creating invite for existing pending invite."""
        # Use force_authenticate and manual tenant context
        api_client.force_authenticate(user=user)

        # Manually set tenant context for the test
        from apps.tenants.middleware import set_current_tenant, set_current_tenant_user
        set_current_tenant(tenant)
        set_current_tenant_user(tenant_owner)

        url = reverse('tenant_invites')
        data = {
            'email': invite.email,
            'role': 'member'
        }
        response = api_client.post(url, data, HTTP_X_TENANT_ID=str(tenant.id))

        assert response.status_code == 400


@pytest.mark.django_db
class TestInviteAccept:
    """Test invite acceptance."""

    def test_accept_invite_success(self, api_client, tenant, invite):
        """Test accepting invite."""
        # Create user with invite email
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user = User.objects.create_user(
            email=invite.email,
            username='inviteduser',
            password='testpass123'
        )

        # Authenticate
        refresh = RefreshToken.for_user(user)
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')

        url = reverse('invite_accept')
        data = {'token': invite.token}
        response = api_client.post(url, data)

        assert response.status_code == 200
        assert TenantUser.objects.filter(
            tenant=tenant,
            user=user
        ).exists()

        # Verify invite is marked as accepted
        invite.refresh_from_db()
        assert invite.status == Invite.Status.ACCEPTED

    def test_accept_invite_wrong_email(self, auth_client, invite):
        """Test accepting invite with wrong email."""
        url = reverse('invite_accept')
        data = {'token': invite.token}
        response = auth_client.post(url, data)

        assert response.status_code == 403

    def test_accept_invite_invalid_token(self, auth_client):
        """Test accepting invite with invalid token."""
        url = reverse('invite_accept')
        data = {'token': 'invalid-token'}
        response = auth_client.post(url, data)

        assert response.status_code == 400
