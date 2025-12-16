"""Tenant URL configuration."""
from django.urls import path

from .views import (
    InviteAcceptView,
    MyTenantsListView,
    TenantCreateView,
    TenantInviteDetailView,
    TenantInviteListCreateView,
    TenantMeView,
    TenantMemberDetailView,
    TenantMembersListView,
)

urlpatterns = [
    # Tenant management
    path('tenants/', TenantCreateView.as_view(), name='tenant_create'),
    path('tenants/me/', TenantMeView.as_view(), name='tenant_me'),
    path('tenants/my/', MyTenantsListView.as_view(), name='my_tenants'),

    # Tenant members
    path('tenants/members/', TenantMembersListView.as_view(), name='tenant_members'),
    path('tenants/members/<uuid:pk>/', TenantMemberDetailView.as_view(), name='tenant_member_detail'),

    # Invites
    path('tenants/invites/', TenantInviteListCreateView.as_view(), name='tenant_invites'),
    path('tenants/invites/<uuid:pk>/', TenantInviteDetailView.as_view(), name='tenant_invite_detail'),
    path('invites/accept/', InviteAcceptView.as_view(), name='invite_accept'),
]
