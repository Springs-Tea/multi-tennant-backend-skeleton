"""Project views - tenant-scoped resource example."""
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import generics, permissions, status
from rest_framework.response import Response

from apps.tenants.middleware import get_current_tenant
from apps.tenants.permissions import IsTenantAdminOrReadOnly

from .models import Project
from .serializers import ProjectCreateSerializer, ProjectSerializer


@extend_schema_view(
    get=extend_schema(
        tags=['Projects'],
        summary='List projects',
        description='List all projects in the current tenant.',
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
        tags=['Projects'],
        summary='Create project',
        description='Create a new project in the current tenant. Requires admin role.',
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
class ProjectListCreateView(generics.ListCreateAPIView):
    """List and create projects for the current tenant."""
    permission_classes = [permissions.IsAuthenticated, IsTenantAdminOrReadOnly]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ProjectCreateSerializer
        return ProjectSerializer

    def get_queryset(self):
        tenant = get_current_tenant()
        if not tenant:
            return Project.objects.none()
        return Project.objects.filter(tenant=tenant).select_related('created_by')

    def perform_create(self, serializer):
        tenant = get_current_tenant()
        serializer.save(
            tenant=tenant,
            created_by=self.request.user
        )

    def create(self, request, *args, **kwargs):
        tenant = get_current_tenant()
        if not tenant:
            return Response(
                {'detail': 'No tenant context. Please provide X-Tenant-ID header.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        # Return full project data
        project = Project.objects.get(pk=serializer.instance.pk)
        return Response(
            ProjectSerializer(project).data,
            status=status.HTTP_201_CREATED
        )


@extend_schema_view(
    get=extend_schema(
        tags=['Projects'],
        summary='Get project',
        description='Get a project by ID.',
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
        tags=['Projects'],
        summary='Update project',
        description='Update a project. Requires admin role.',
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
        tags=['Projects'],
        summary='Partial update project',
        description='Partially update a project. Requires admin role.',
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
        tags=['Projects'],
        summary='Delete project',
        description='Delete a project. Requires admin role.',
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
class ProjectDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Get, update, or delete a project."""
    serializer_class = ProjectSerializer
    permission_classes = [permissions.IsAuthenticated, IsTenantAdminOrReadOnly]

    def get_queryset(self):
        tenant = get_current_tenant()
        if not tenant:
            return Project.objects.none()
        return Project.objects.filter(tenant=tenant).select_related('created_by')
