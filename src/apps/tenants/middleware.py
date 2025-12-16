"""Tenant context middleware for multi-tenancy."""
import threading

from django.http import JsonResponse

# Thread-local storage for current tenant context
_thread_locals = threading.local()


def get_current_tenant():
    """Get the current tenant from thread-local storage."""
    return getattr(_thread_locals, 'tenant', None)


def set_current_tenant(tenant):
    """Set the current tenant in thread-local storage."""
    _thread_locals.tenant = tenant


def get_current_tenant_user():
    """Get the current tenant user (membership) from thread-local storage."""
    return getattr(_thread_locals, 'tenant_user', None)


def set_current_tenant_user(tenant_user):
    """Set the current tenant user in thread-local storage."""
    _thread_locals.tenant_user = tenant_user


def _get_user_from_jwt(request):
    """
    Try to authenticate user from JWT token.
    DRF authentication happens at view level, so we need to manually
    authenticate in middleware for tenant context.
    """
    from rest_framework_simplejwt.authentication import JWTAuthentication

    auth = JWTAuthentication()
    try:
        result = auth.authenticate(request)
        if result:
            return result[0]  # Return user
    except Exception:
        pass
    return None


class TenantMiddleware:
    """
    Middleware to set tenant context based on X-Tenant-ID header.

    For authenticated requests, validates that the user belongs to the tenant.
    Sets thread-local tenant and tenant_user for use in views and querysets.
    """

    # Paths that don't require tenant context
    EXCLUDED_PATHS = [
        '/admin/',
        '/api/schema/',
        '/api/docs/',
        '/api/redoc/',
        '/api/v1/auth/',
        '/api/v1/users/register/',
        '/api/v1/tenants/',  # Creating tenant doesn't need tenant context
        '/api/v1/invites/accept/',  # Accept invite doesn't need tenant context
    ]

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Clear any previous tenant context
        set_current_tenant(None)
        set_current_tenant_user(None)

        # Skip middleware for excluded paths
        if self._is_excluded_path(request.path):
            return self.get_response(request)

        # Get tenant ID from header
        tenant_id = request.headers.get('X-Tenant-ID')

        if tenant_id:
            # Try to get user from session first, then JWT
            user = None
            if request.user.is_authenticated:
                user = request.user
            else:
                # Try JWT authentication
                user = _get_user_from_jwt(request)

            if user:
                # Import here to avoid circular imports
                from apps.tenants.models import Tenant, TenantUser

                try:
                    tenant = Tenant.objects.get(id=tenant_id, is_active=True)

                    # Check if user is superadmin (can access any tenant)
                    if user.is_superadmin:
                        set_current_tenant(tenant)
                    else:
                        # Check if user belongs to this tenant
                        try:
                            tenant_user = TenantUser.objects.get(
                                tenant=tenant,
                                user=user
                            )
                            set_current_tenant(tenant)
                            set_current_tenant_user(tenant_user)
                        except TenantUser.DoesNotExist:
                            return JsonResponse(
                                {'detail': 'You do not have access to this tenant.'},
                                status=403
                            )
                except Tenant.DoesNotExist:
                    return JsonResponse(
                        {'detail': 'Tenant not found.'},
                        status=404
                    )

        response = self.get_response(request)
        return response

    def _is_excluded_path(self, path):
        """Check if path is excluded from tenant context requirement."""
        # Exact match for some paths
        if path in ['/api/v1/tenants/', '/api/v1/invites/accept/']:
            return True

        # Prefix match for other paths
        for excluded in self.EXCLUDED_PATHS:
            if path.startswith(excluded):
                return True
        return False
