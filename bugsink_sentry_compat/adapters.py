"""
Data adapters: Convert Bugsink models to Sentry API format
"""


def project_to_sentry(project):
    """Convert Bugsink Project to Sentry Project format"""
    return {
        "id": str(project.id),
        "slug": project.slug,
        "name": project.name,
        "organization": {
            "id": str(project.team.id) if project.team else "default",
            "slug": project.team.slug if project.team else "default",
            "name": project.team.name if project.team else "Default Organization",
        },
        "status": "active",
        "platform": "other",
        "dateCreated": _get_created_at(project),
    }


def issue_to_sentry(issue):
    """Convert Bugsink Issue to Sentry Issue format"""
    return {
        "id": str(issue.id),
        "title": _get_issue_title(issue),
        "culprit": issue.last_frame_function or "",
        "level": _infer_level(issue),
        "status": _infer_status(issue),
        "firstSeen": _format_datetime(issue.first_seen),
        "lastSeen": _format_datetime(issue.last_seen),
        "count": issue.digested_event_count,
        "project": {
            "id": str(issue.project.id),
            "name": issue.project.name,
            "slug": issue.project.slug,
        },
    }


def _get_issue_title(issue):
    """Generate issue title from available fields"""
    if issue.calculated_value:
        return issue.calculated_value
    if issue.calculated_type:
        return issue.calculated_type
    return "Unknown Issue"


def _infer_level(issue):
    """Infer Sentry level from issue type"""
    type_lower = (issue.calculated_type or "").lower()
    value_lower = (issue.calculated_value or "").lower()
    
    if "error" in type_lower or "error" in value_lower:
        return "error"
    elif "warning" in type_lower or "warn" in type_lower:
        return "warning"
    elif "info" in type_lower:
        return "info"
    elif "debug" in type_lower:
        return "debug"
    
    return "error"  # default


def _infer_status(issue):
    """Map Bugsink status to Sentry status"""
    if issue.is_muted:
        return "ignored"
    if issue.is_resolved:
        return "resolved"
    return "unresolved"


def _get_created_at(project):
    """Get project creation time"""
    if hasattr(project, 'created_at') and project.created_at:
        return _format_datetime(project.created_at)
    return None


def _format_datetime(dt):
    """Format datetime for Sentry API"""
    if dt:
        return dt.isoformat()
    return None