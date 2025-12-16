"""Tests for projects (tenant-scoped resource)."""
import pytest
from django.urls import reverse

from apps.projects.models import Project
from apps.tenants.models import TenantUser


@pytest.mark.django_db
class TestProjectList:
    """Test project list endpoint."""

    def test_list_projects(self, auth_client_with_tenant, tenant, tenant_owner):
        """Test listing projects."""
        # Create a project
        Project.objects.create(
            tenant=tenant,
            name='Test Project',
            description='A test project'
        )

        url = reverse('project_list')
        response = auth_client_with_tenant.get(url)

        assert response.status_code == 200
        assert len(response.data['results']) == 1

    def test_list_projects_isolation(
        self, auth_client_with_tenant, tenant, tenant2, tenant_owner
    ):
        """Test projects are isolated by tenant."""
        # Create projects in both tenants
        Project.objects.create(tenant=tenant, name='Project 1')
        Project.objects.create(tenant=tenant2, name='Project 2')

        url = reverse('project_list')
        response = auth_client_with_tenant.get(url)

        assert response.status_code == 200
        assert len(response.data['results']) == 1
        assert response.data['results'][0]['name'] == 'Project 1'


@pytest.mark.django_db
class TestProjectCreate:
    """Test project creation."""

    def test_create_project_as_owner(
        self, auth_client_with_tenant, tenant, tenant_owner, user
    ):
        """Test creating project as owner."""
        url = reverse('project_list')
        data = {
            'name': 'New Project',
            'description': 'A new project'
        }
        response = auth_client_with_tenant.post(url, data)

        assert response.status_code == 201
        assert response.data['name'] == 'New Project'
        assert response.data['created_by_email'] == user.email

    def test_create_project_as_member_fails(
        self, api_client, tenant, user2
    ):
        """Test member cannot create project."""
        from rest_framework_simplejwt.tokens import RefreshToken

        # Create member
        TenantUser.objects.create(
            tenant=tenant,
            user=user2,
            role=TenantUser.Role.MEMBER
        )

        # Authenticate as member
        refresh = RefreshToken.for_user(user2)
        api_client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}',
            HTTP_X_TENANT_ID=str(tenant.id)
        )

        url = reverse('project_list')
        data = {'name': 'New Project'}
        response = api_client.post(url, data)

        assert response.status_code == 403


@pytest.mark.django_db
class TestProjectDetail:
    """Test project detail endpoint."""

    def test_get_project(self, auth_client_with_tenant, tenant, tenant_owner):
        """Test getting project details."""
        project = Project.objects.create(
            tenant=tenant,
            name='Test Project'
        )

        url = reverse('project_detail', kwargs={'pk': project.id})
        response = auth_client_with_tenant.get(url)

        assert response.status_code == 200
        assert response.data['name'] == 'Test Project'

    def test_update_project_as_owner(
        self, auth_client_with_tenant, tenant, tenant_owner
    ):
        """Test updating project as owner."""
        project = Project.objects.create(
            tenant=tenant,
            name='Test Project'
        )

        url = reverse('project_detail', kwargs={'pk': project.id})
        data = {'name': 'Updated Project'}
        response = auth_client_with_tenant.patch(url, data)

        assert response.status_code == 200
        assert response.data['name'] == 'Updated Project'

    def test_delete_project(self, auth_client_with_tenant, tenant, tenant_owner):
        """Test deleting project."""
        project = Project.objects.create(
            tenant=tenant,
            name='Test Project'
        )

        url = reverse('project_detail', kwargs={'pk': project.id})
        response = auth_client_with_tenant.delete(url)

        assert response.status_code == 204
        assert not Project.objects.filter(id=project.id).exists()
