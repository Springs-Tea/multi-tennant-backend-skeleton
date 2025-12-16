"""Project URL configuration."""
from django.urls import path

from .views import ProjectDetailView, ProjectListCreateView

urlpatterns = [
    path('projects/', ProjectListCreateView.as_view(), name='project_list'),
    path('projects/<uuid:pk>/', ProjectDetailView.as_view(), name='project_detail'),
]
