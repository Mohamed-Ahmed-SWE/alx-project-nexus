from django.contrib import messages
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView as DjangoLoginView
from django.shortcuts import redirect, render, resolve_url
from django.views.decorators.http import require_POST

from users.forms import CustomPasswordChangeForm, CustomUserCreationForm, LoginForm, UserUpdateForm


class LoginView(DjangoLoginView):
    template_name = "dashboard/login.html"
    authentication_form = LoginForm

    def get_default_redirect_url(self):
        return resolve_url("dashboard_home" if self.request.user.is_staff else "shop")


@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")


def signup_view(request):
    form = CustomUserCreationForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Account created. Please log in.")
        return redirect("login")
    return render(request, "dashboard/signup.html", {"form": form})


@login_required
def profile(request):
    return render(request, "dashboard/profile.html")


def render_settings(request, **forms):
    context = {
        "form": forms.get("form") or UserUpdateForm(instance=request.user),
        "password_form": forms.get("password_form") or CustomPasswordChangeForm(user=request.user),
    }
    return render(request, "dashboard/settings.html", context)


@login_required
def settings(request):
    if request.method != "POST":
        return render_settings(request)
    form = UserUpdateForm(request.POST, instance=request.user)
    if not form.is_valid():
        # The failed form already changed request.user in memory.
        request.user.refresh_from_db()
        return render_settings(request, form=form)
    form.save()
    messages.success(request, "Your details were saved.")
    return redirect("settings")


@login_required
@require_POST
def password_change(request):
    form = CustomPasswordChangeForm(user=request.user, data=request.POST)
    if not form.is_valid():
        return render_settings(request, password_form=form)
    update_session_auth_hash(request, form.save())
    messages.success(request, "Your password was changed.")
    return redirect("settings")


@login_required
def account_delete(request):
    """A user can delete only their own account."""
    if request.method == "POST":
        user = request.user
        logout(request)
        user.delete()
        messages.success(request, "Your account was deleted.")
        return redirect("login")
    context = {
        "title": "Delete your account?",
        "text": "Your account, cart and orders are removed for good.",
        "back": "settings",
    }
    return render(request, "dashboard/confirm_delete.html", context)
