"""
URL configuration for Sentry API compatibility layer
"""

from django.urls import path
from . import views

urlpatterns = [
    # Organization projects
    path(
        'organizations/<slug:organization_slug>/projects/',
        views.organization_projects,
        name='sentry-organization-projects'
    ),
    
    # Project detail
    path(
        'projects/<slug:organization_slug>/<slug:project_slug>/',
        views.project_detail,
        name='sentry-project-detail'
    ),
    
    # Project issues
    path(
        'projects/<slug:organization_slug>/<slug:project_slug>/issues/',
        views.project_issues,
        name='sentry-project-issues'
    ),
]