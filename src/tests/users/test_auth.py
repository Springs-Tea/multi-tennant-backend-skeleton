"""Tests for user authentication."""
import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

User = get_user_model()


@pytest.mark.django_db
class TestUserRegistration:
    """Test user registration endpoint."""

    def test_register_user_success(self, api_client):
        """Test successful user registration."""
        url = reverse('user_register')
        data = {
            'email': 'newuser@example.com',
            'username': 'newuser',
            'password': 'securepass123',
            'password_confirm': 'securepass123',
            'first_name': 'New',
            'last_name': 'User'
        }
        response = api_client.post(url, data)

        assert response.status_code == 201
        assert response.data['email'] == 'newuser@example.com'
        assert 'password' not in response.data

    def test_register_user_password_mismatch(self, api_client):
        """Test registration with mismatched passwords."""
        url = reverse('user_register')
        data = {
            'email': 'newuser@example.com',
            'username': 'newuser',
            'password': 'securepass123',
            'password_confirm': 'differentpass123'
        }
        response = api_client.post(url, data)

        assert response.status_code == 400
        assert 'password_confirm' in response.data

    def test_register_user_duplicate_email(self, api_client, user):
        """Test registration with existing email."""
        url = reverse('user_register')
        data = {
            'email': user.email,
            'username': 'newuser',
            'password': 'securepass123',
            'password_confirm': 'securepass123'
        }
        response = api_client.post(url, data)

        assert response.status_code == 400


@pytest.mark.django_db
class TestTokenObtain:
    """Test JWT token obtain endpoint."""

    def test_obtain_token_success(self, api_client, user):
        """Test successful token obtain."""
        url = reverse('token_obtain_pair')
        data = {
            'email': user.email,
            'password': 'testpass123'
        }
        response = api_client.post(url, data)

        assert response.status_code == 200
        assert 'access' in response.data
        assert 'refresh' in response.data

    def test_obtain_token_invalid_credentials(self, api_client, user):
        """Test token obtain with invalid credentials."""
        url = reverse('token_obtain_pair')
        data = {
            'email': user.email,
            'password': 'wrongpassword'
        }
        response = api_client.post(url, data)

        assert response.status_code == 401


@pytest.mark.django_db
class TestUserMe:
    """Test user me endpoint."""

    def test_get_current_user(self, auth_client, user):
        """Test getting current user details."""
        url = reverse('user_me')
        response = auth_client.get(url)

        assert response.status_code == 200
        assert response.data['email'] == user.email

    def test_get_current_user_unauthenticated(self, api_client):
        """Test getting current user without authentication."""
        url = reverse('user_me')
        response = api_client.get(url)

        assert response.status_code == 401

    def test_update_current_user(self, auth_client, user):
        """Test updating current user."""
        url = reverse('user_me')
        data = {'first_name': 'Updated'}
        response = auth_client.patch(url, data)

        assert response.status_code == 200
        assert response.data['first_name'] == 'Updated'
