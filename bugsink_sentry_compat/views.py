"""
Views for Sentry API compatibility layer

Implements Sentry-compatible REST API endpoints.
"""

from django.http import JsonResponse
from django.shortcuts import get_object_or_404

from .auth import require_auth
from .adapters import project_to_sentry, issue_to_sentry


@require_auth
def organization_projects(request, organization_slug):
    """
    GET /api/0/organizations/{organization_slug}/projects/
    
    List all projects in an organization (Bugsink Team).
    """
    from projects.models import Project
    
    projects = Project.objects.filter(
        team__slug=organization_slug,
        is_deleted=False
    ).select_related('team')
    
    data = [project_to_sentry(p) for p in projects]
    return JsonResponse(data, safe=False)


@require_auth
def project_detail(request, organization_slug, project_slug):
    """
    GET /api/0/projects/{organization_slug}/{project_slug}/
    
    Get project details.
    """
    from projects.models import Project
    
    project = get_object_or_404(
        Project,
        team__slug=organization_slug,
        slug=project_slug,
        is_deleted=False
    )
    
    return JsonResponse(project_to_sentry(project))


@require_auth
def project_issues(request, organization_slug, project_slug):
    """
    GET /api/0/projects/{organization_slug}/{project_slug}/issues/
    
    List issues for a project.
    """
    from projects.models import Project
    from issues.models import Issue
    
    project = get_object_or_404(
        Project,
        team__slug=organization_slug,
        slug=project_slug,
        is_deleted=False
    )
    
    # Get query parameters
    limit = int(request.GET.get('limit', 100))
    limit = min(limit, 100)  # Cap at 100
    
    # Get issues, ordered by most recent
    issues = Issue.objects.filter(
        project=project,
        is_deleted=False
    ).select_related('project', 'project__team').order_by('-last_seen')[:limit]
    
    data = [issue_to_sentry(i) for i in issues]
    return JsonResponse(data, safe=False)