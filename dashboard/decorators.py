from django.contrib.auth.decorators import login_required, user_passes_test


def staff_required(view):
    """Allow only logged-in staff users."""
    return login_required(user_passes_test(lambda user: user.is_staff)(view))
