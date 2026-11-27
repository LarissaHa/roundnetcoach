from django.conf import settings
from django.core.exceptions import PermissionDenied
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import BasePermission

from accounts.models import User


def is_coach(user):
    return bool(
        user and user.is_authenticated and user.is_active
        and (user.is_superuser or user.role in (User.Role.COACH, User.Role.ADMIN))
    )


def require_coach(request):
    user = getattr(request, 'user', None)
    if not is_coach(user):
        raise PermissionDenied('An active coach or admin account is required.')
    return user


class MCPTokenAuthentication(TokenAuthentication):
    # Keep the standard DRF token header: Authorization: Token <key>.
    pass


class MCPPermission(BasePermission):
    def has_permission(self, request, view):
        # Native/server-side clients normally omit Origin. Reject unexpected
        # browser origins; add a trusted origin explicitly if ever needed.
        origin = request.headers.get('Origin')
        allowed = set(getattr(settings, 'ROUNDNET_MCP_ALLOWED_ORIGINS', ()))
        allowed.add(f'{request.scheme}://{request.get_host()}')
        return is_coach(request.user) and (origin is None or origin in allowed)
