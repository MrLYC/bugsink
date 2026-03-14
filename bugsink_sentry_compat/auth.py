"""
Authentication for Sentry API compatibility layer

Uses Bugsink's existing AuthToken model for authentication.
"""

from django.http import JsonResponse


def get_auth_token_from_request(request):
    """Extract Bearer token from Authorization header"""
    auth_header = request.META.get('HTTP_AUTHORIZATION', '')
    
    if not auth_header.startswith('Bearer '):
        return None
    
    return auth_header[7:].strip()


def authenticate_request(request):
    """
    Authenticate request using Bugsink AuthToken.
    
    Returns:
        AuthToken instance if valid, None otherwise
    """
    from bsmain.models import AuthToken
    
    token = get_auth_token_from_request(request)
    if not token:
        return None
    
    try:
        return AuthToken.objects.get(token=token)
    except AuthToken.DoesNotExist:
        return None


def require_auth(view_func):
    """Decorator to require authentication on views"""
    def wrapper(request, *args, **kwargs):
        auth_token = authenticate_request(request)
        if not auth_token:
            return JsonResponse(
                {"detail": "Authentication credentials were not provided."},
                status=401
            )
        # Store auth token on request for potential use
        request.auth_token = auth_token
        return view_func(request, *args, **kwargs)
    return wrapper