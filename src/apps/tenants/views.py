"""Tenant views."""
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .middleware import get_current_tenant
from .models import Invite, Tenant, TenantUser
from .permissions import IsTenantAdmin, IsTenantMember, IsTenantOwner
from .serializers import (
    InviteAcceptSerializer,
    InviteCreateSerializer,
    InviteSerializer,
    TenantCreateSerializer,
    TenantSerializer,
    TenantUserSerializer,
    TenantUserUpdateSerializer,
)


@extend_schema_view(
    post=extend_schema(
        tags=['Tenants'],
        summary='Create a new tenant',
        description='Create a new organization/workspace. The creator becomes the owner.'
    )
)
class TenantCreateView(generics.CreateAPIView):
    """Create a new tenant endpoint."""
    serializer_class = TenantCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tenant = serializer.save()
        return Response(
            TenantSerializer(tenant).data,
            status=status.HTTP_201_CREATED
        )


@extend_schema_view(
    get=extend_schema(
        tags=['Tenants'],
        summary='Get current tenant',
        description='Get details of the current tenant (from X-Tenant-ID header).',
        parameters=[
            OpenApiParameter(
                name='X-Tenant-ID',
                type=str,
                location=OpenApiParameter.HEADER,
                description='Tenant UUID',
                required=True
            )
        ]
    ),
    put=extend_schema(
        tags=['Tenants'],
        summary='Update current tenant',
        description='Update the current tenant. Requires admin or owner role.',
        parameters=[
            OpenApiParameter(
                name='X-Tenant-ID',
                type=str,
                location=OpenApiParameter.HEADER,
                description='Tenant UUID',
                required=True
            )
        ]
    ),
    patch=extend_schema(
        tags=['Tenants'],
        summary='Partial update current tenant',
        description='Partially update the current tenant. Requires admin or owner role.',
        parameters=[
            OpenApiParameter(
                name='X-Tenant-ID',
                type=str,
                location=OpenApiParameter.HEADER,
                description='Tenant UUID',
                required=True
            )
        ]
    )
)
class TenantMeView(generics.RetrieveUpdateAPIView):
    """Get/Update current tenant endpoint."""
    serializer_class = TenantSerializer
    permission_classes = [permissions.IsAuthenticated, IsTenantMember]

    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH']:
            return [permissions.IsAuthenticated(), IsTenantAdmin()]
        return super().get_permissions()

    def get_object(self):
        tenant = get_current_tenant()
        if not tenant:
            from rest_framework.exceptions import NotFound
            raise NotFound('No tenant context. Please provide X-Tenant-ID header.')
        return tenant


@extend_schema_view(
    get=extend_schema(
        tags=['Tenants'],
        summary='List my tenants',
        description='List all tenants the current user belongs to.'
    )
)
class MyTenantsListView(generics.ListAPIView):
    """List all tenants the current user belongs to."""
    serializer_class = TenantSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Tenant.objects.filter(
            tenant_users__user=self.request.user,
            is_active=True
        ).distinct()


@extend_schema_view(
    get=extend_schema(
        tags=['Tenants'],
        summary='List tenant members',
        description='List all members of the current tenant.',
        parameters=[
            OpenApiParameter(
                name='X-Tenant-ID',
                type=str,
                location=OpenApiParameter.HEADER,
                description='Tenant UUID',
                required=True
            )
        ]
    )
)
class TenantMembersListView(generics.ListAPIView):
    """List all members of the current tenant."""
    serializer_class = TenantUserSerializer
    permission_classes = [permissions.IsAuthenticated, IsTenantMember]

    def get_queryset(self):
        tenant = get_current_tenant()
        if not tenant:
            return TenantUser.objects.none()
        return TenantUser.objects.filter(tenant=tenant).select_related('user')


@extend_schema_view(
    put=extend_schema(
        tags=['Tenants'],
        summary='Update member role',
        description='Update a tenant member role. Requires owner role.',
        parameters=[
            OpenApiParameter(
                name='X-Tenant-ID',
                type=str,
                location=OpenApiParameter.HEADER,
                description='Tenant UUID',
                required=True
            )
        ]
    ),
    patch=extend_schema(
        tags=['Tenants'],
        summary='Partial update member role',
        description='Update a tenant member role. Requires owner role.',
        parameters=[
            OpenApiParameter(
                name='X-Tenant-ID',
                type=str,
                location=OpenApiParameter.HEADER,
                description='Tenant UUID',
                required=True
            )
        ]
    ),
    delete=extend_schema(
        tags=['Tenants'],
        summary='Remove member',
        description='Remove a member from the tenant. Requires admin or owner role.',
        parameters=[
            OpenApiParameter(
                name='X-Tenant-ID',
                type=str,
                location=OpenApiParameter.HEADER,
                description='Tenant UUID',
                required=True
            )
        ]
    )
)
class TenantMemberDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Update or remove a tenant member."""
    permission_classes = [permissions.IsAuthenticated, IsTenantAdmin]

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return TenantUserUpdateSerializer
        return TenantUserSerializer

    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH']:
            # Only owner can change roles
            return [permissions.IsAuthenticated(), IsTenantOwner()]
        return super().get_permissions()

    def get_queryset(self):
        tenant = get_current_tenant()
        if not tenant:
            return TenantUser.objects.none()
        return TenantUser.objects.filter(tenant=tenant).select_related('user')

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()

        # Prevent owner from removing themselves
        if instance.role == TenantUser.Role.OWNER and instance.user == request.user:
            return Response(
                {'detail': 'Owner cannot remove themselves. Transfer ownership first.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)


# Invite views

@extend_schema_view(
    get=extend_schema(
        tags=['Invites'],
        summary='List tenant invites',
        description='List all invites for the current tenant. Requires admin role.',
        parameters=[
            OpenApiParameter(
                name='X-Tenant-ID',
                type=str,
                location=OpenApiParameter.HEADER,
                description='Tenant UUID',
                required=True
            )
        ]
    ),
    post=extend_schema(
        tags=['Invites'],
        summary='Create invite',
        description='Send an invite to join the tenant. Requires admin role.',
        parameters=[
            OpenApiParameter(
                name='X-Tenant-ID',
                type=str,
                location=OpenApiParameter.HEADER,
                description='Tenant UUID',
                required=True
            )
        ]
    )
)
class TenantInviteListCreateView(generics.ListCreateAPIView):
    """List and create invites for the current tenant."""
    permission_classes = [permissions.IsAuthenticated, IsTenantAdmin]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return InviteCreateSerializer
        return InviteSerializer

    def get_queryset(self):
        tenant = get_current_tenant()
        if not tenant:
            return Invite.objects.none()
        return Invite.objects.filter(tenant=tenant).select_related(
            'tenant', 'invited_by'
        ).order_by('-created_at')

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['tenant'] = get_current_tenant()
        return context

    def perform_create(self, serializer):
        tenant = get_current_tenant()
        invite = serializer.save(
            tenant=tenant,
            invited_by=self.request.user
        )

        # Send invite email (async via Celery in production)
        self._send_invite_email(invite)

    def _send_invite_email(self, invite):
        """Send invite email."""
        frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')
        invite_url = f'{frontend_url}/invites/accept?token={invite.token}'

        try:
            send_mail(
                subject=f'Invitation to join {invite.tenant.name}',
                message=f'''
You have been invited to join {invite.tenant.name}.

Click the link below to accept the invitation:
{invite_url}

This invitation will expire on {invite.expires_at.strftime('%Y-%m-%d %H:%M UTC')}.

If you did not expect this invitation, you can safely ignore this email.
                ''',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[invite.email],
                fail_silently=True,
            )
        except Exception:
            # Log error in production - for PoC we silently fail
            pass


@extend_schema_view(
    delete=extend_schema(
        tags=['Invites'],
        summary='Cancel invite',
        description='Cancel a pending invite. Requires admin role.',
        parameters=[
            OpenApiParameter(
                name='X-Tenant-ID',
                type=str,
                location=OpenApiParameter.HEADER,
                description='Tenant UUID',
                required=True
            )
        ]
    )
)
class TenantInviteDetailView(generics.RetrieveDestroyAPIView):
    """Get or cancel a tenant invite."""
    serializer_class = InviteSerializer
    permission_classes = [permissions.IsAuthenticated, IsTenantAdmin]

    def get_queryset(self):
        tenant = get_current_tenant()
        if not tenant:
            return Invite.objects.none()
        return Invite.objects.filter(tenant=tenant)

    def perform_destroy(self, instance):
        instance.status = Invite.Status.CANCELLED
        instance.save()


@extend_schema(
    tags=['Invites'],
    summary='Accept invite',
    description='Accept an invite to join a tenant using the token.',
)
class InviteAcceptView(APIView):
    """Accept an invite endpoint."""
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        serializer = InviteAcceptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        token = serializer.validated_data['token']
        invite = Invite.objects.select_for_update().get(token=token)

        # Double check validity
        if not invite.is_valid():
            return Response(
                {'detail': 'This invite has expired or is no longer valid.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if user email matches invite email
        if invite.email.lower() != request.user.email.lower():
            return Response(
                {'detail': 'This invite was sent to a different email address.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Check if user is already a member
        if TenantUser.objects.filter(
            tenant=invite.tenant,
            user=request.user
        ).exists():
            invite.status = Invite.Status.ACCEPTED
            invite.save()
            return Response(
                {'detail': 'You are already a member of this tenant.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Create tenant user
        TenantUser.objects.create(
            tenant=invite.tenant,
            user=request.user,
            role=invite.role
        )

        # Mark invite as accepted
        invite.status = Invite.Status.ACCEPTED
        invite.save()

        return Response({
            'detail': f'Successfully joined {invite.tenant.name}.',
            'tenant': TenantSerializer(invite.tenant).data
        })
