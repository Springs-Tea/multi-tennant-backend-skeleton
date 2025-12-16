"""Tenant serializers."""
from django.contrib.auth import get_user_model
from django.utils.text import slugify
from rest_framework import serializers

from .models import Invite, Tenant, TenantUser

User = get_user_model()


class TenantSerializer(serializers.ModelSerializer):
    """Serializer for tenant details."""

    class Meta:
        model = Tenant
        fields = ['id', 'name', 'slug', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'slug', 'created_at', 'updated_at']


class TenantCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating a tenant."""

    class Meta:
        model = Tenant
        fields = ['name', 'slug']
        extra_kwargs = {
            'slug': {'required': False}
        }

    def validate_slug(self, value):
        if value and Tenant.objects.filter(slug=value).exists():
            raise serializers.ValidationError('This slug is already taken.')
        return value

    def create(self, validated_data):
        # Auto-generate slug if not provided
        if 'slug' not in validated_data or not validated_data['slug']:
            base_slug = slugify(validated_data['name'])
            slug = base_slug
            counter = 1
            while Tenant.objects.filter(slug=slug).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            validated_data['slug'] = slug

        tenant = Tenant.objects.create(**validated_data)

        # Add the creator as owner
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            TenantUser.objects.create(
                tenant=tenant,
                user=request.user,
                role=TenantUser.Role.OWNER
            )

        return tenant


class TenantUserSerializer(serializers.ModelSerializer):
    """Serializer for tenant user membership."""
    email = serializers.EmailField(source='user.email', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    first_name = serializers.CharField(source='user.first_name', read_only=True)
    last_name = serializers.CharField(source='user.last_name', read_only=True)

    class Meta:
        model = TenantUser
        fields = ['id', 'user', 'email', 'username', 'first_name', 'last_name',
                  'role', 'created_at', 'updated_at']
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class TenantUserUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating tenant user role."""

    class Meta:
        model = TenantUser
        fields = ['role']


class InviteSerializer(serializers.ModelSerializer):
    """Serializer for invite details."""
    invited_by_email = serializers.EmailField(
        source='invited_by.email',
        read_only=True
    )
    tenant_name = serializers.CharField(source='tenant.name', read_only=True)

    class Meta:
        model = Invite
        fields = ['id', 'tenant', 'tenant_name', 'email', 'role', 'status',
                  'invited_by', 'invited_by_email', 'expires_at', 'created_at']
        read_only_fields = ['id', 'tenant', 'status', 'invited_by', 'expires_at',
                            'created_at']


class InviteCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating an invite."""

    class Meta:
        model = Invite
        fields = ['email', 'role']

    def validate_email(self, value):
        tenant = self.context.get('tenant')
        if tenant:
            # Check if user is already a member
            if TenantUser.objects.filter(
                tenant=tenant,
                user__email=value
            ).exists():
                raise serializers.ValidationError(
                    'This user is already a member of this tenant.'
                )
            # Check if there's already a pending invite
            if Invite.objects.filter(
                tenant=tenant,
                email=value,
                status=Invite.Status.PENDING
            ).exists():
                raise serializers.ValidationError(
                    'There is already a pending invite for this email.'
                )
        return value


class InviteAcceptSerializer(serializers.Serializer):
    """Serializer for accepting an invite."""
    token = serializers.CharField(max_length=64)

    def validate_token(self, value):
        try:
            invite = Invite.objects.get(token=value)
            if not invite.is_valid():
                raise serializers.ValidationError('This invite has expired or is no longer valid.')
            return value
        except Invite.DoesNotExist:
            raise serializers.ValidationError('Invalid invite token.')
