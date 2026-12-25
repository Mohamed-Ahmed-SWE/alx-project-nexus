from django.contrib import messages
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from dashboard.decorators import staff_required


def can_manage(actor, target):
    """Staff cannot change themselves, and only a superuser can change a superuser."""
    return actor != target and (actor.is_superuser or not target.is_superuser)


@staff_required
def users_list(request):
    users = User.objects.order_by("username")
    search = request.GET.get("search", "").strip()
    role = request.GET.get("role", "")
    if search:
        users = users.filter(Q(username__icontains=search) | Q(email__icontains=search))
    if role in ("admin", "user"):
        users = users.filter(is_staff=(role == "admin"))
    context = {
        "page_obj": Paginator(users, 10).get_page(request.GET.get("page")),
        "search": search,
        "role": role,
    }
    return render(request, "dashboard/users.html", context)


@staff_required
def user_update_role(request, pk):
    account = get_object_or_404(User, pk=pk)
    if not can_manage(request.user, account):
        messages.error(request, "You cannot change the role of this account.")
        return redirect("users_list")
    if request.method == "POST":
        account.is_staff = request.POST.get("role") == "admin"
        account.save(update_fields=["is_staff"])
        messages.success(request, f"{account.username} is now {'an admin' if account.is_staff else 'a customer'}.")
        return redirect("users_list")
    return render(request, "dashboard/user_role_form.html", {"account": account})


@staff_required
def admin_user_delete(request, pk):
    account = get_object_or_404(User, pk=pk)
    if not can_manage(request.user, account):
        messages.error(request, "You cannot delete this account.")
        return redirect("users_list")
    if request.method == "POST":
        account.delete()
        messages.success(request, "User deleted.")
        return redirect("users_list")
    context = {
        "title": f"Delete {account.username}?",
        "text": "The account, its cart and its orders are removed for good.",
        "back": "users_list",
    }
    return render(request, "dashboard/confirm_delete.html", context)
