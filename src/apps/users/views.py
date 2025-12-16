"""User views."""
from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import generics, permissions, status
from rest_framework.response import Response

from .serializers import UserRegistrationSerializer, UserSerializer

User = get_user_model()


@extend_schema_view(
    post=extend_schema(
        tags=['Auth'],
        summary='Register a new user',
        description='Create a new user account.'
    )
)
class UserRegistrationView(generics.CreateAPIView):
    """User registration endpoint."""
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            UserSerializer(user).data,
            status=status.HTTP_201_CREATED
        )


@extend_schema_view(
    get=extend_schema(
        tags=['Users'],
        summary='Get current user',
        description='Get the currently authenticated user details.'
    ),
    put=extend_schema(
        tags=['Users'],
        summary='Update current user',
        description='Update the currently authenticated user details.'
    ),
    patch=extend_schema(
        tags=['Users'],
        summary='Partial update current user',
        description='Partially update the currently authenticated user details.'
    )
)
class UserMeView(generics.RetrieveUpdateAPIView):
    """Get/Update current user endpoint."""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user
