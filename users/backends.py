from hashlib import sha256

from django.contrib.auth.backends import ModelBackend
from django.core.cache import cache
from django.core.exceptions import PermissionDenied

MAX_FAILURES = 5
BLOCK_SECONDS = 300


def hash_name(username):
    """Cache keys must be short and must not contain spaces."""
    return sha256(username.lower().encode()).hexdigest()[:32]


class LimitedLoginBackend(ModelBackend):
    """Stop password guessing on the website, the API and the admin site."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None or password is None:
            return None
        address = request.META.get("REMOTE_ADDR", "") if request else ""
        key = f"login:{hash_name(username)}:{address}"
        if cache.get(key, 0) >= MAX_FAILURES:
            raise PermissionDenied
        user = super().authenticate(request, username=username, password=password, **kwargs)
        if user is None:
            cache.add(key, 0, BLOCK_SECONDS)
            cache.incr(key)
        else:
            cache.delete(key)
        return user
