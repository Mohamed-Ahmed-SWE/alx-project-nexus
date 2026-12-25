from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from dashboard.decorators import staff_required
from orders.forms import OrderForm
from orders.models import Order


def visible_orders(user):
    orders = Order.objects.all()
    return orders if user.is_staff else orders.filter(user=user)


@login_required
def orders_list(request):
    orders = visible_orders(request.user)
    counts = orders.aggregate(
        total=Count("pk"),
        **{status.lower(): Count("pk", filter=Q(status=status)) for status, _ in Order.STATUS_CHOICES},
    )
    search = request.GET.get("search", "").strip()
    status = request.GET.get("status", "")
    if search:
        matches = Q(user__username__icontains=search)
        number = search.lstrip("#")
        if number.isdecimal() and len(number) < 10:
            matches |= Q(pk=int(number))
        orders = orders.filter(matches)
    if status in dict(Order.STATUS_CHOICES):
        orders = orders.filter(status=status)
    context = {
        "page_obj": Paginator(orders.with_details(), 10).get_page(request.GET.get("page")),
        "counts": counts,
        "statuses": [value for value, _ in Order.STATUS_CHOICES],
        "search": search,
        "status": status,
    }
    return render(request, "dashboard/orders.html", context)


@login_required
def order_detail(request, pk):
    order = get_object_or_404(visible_orders(request.user).with_details(), pk=pk)
    form = OrderForm(instance=order) if request.user.is_staff else None
    return render(request, "dashboard/order_detail.html", {"order": order, "form": form})


@staff_required
def order_update(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == "POST":
        form = OrderForm(request.POST, instance=order)
        if form.is_valid():
            form.save()
            messages.success(request, f"Order #{order.pk} is now {order.status}.")
        else:
            messages.error(request, "Choose a valid status.")
    return redirect("order_detail", pk=pk)


@staff_required
def order_delete(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == "POST":
        order.delete()
        messages.success(request, "Order deleted.")
        return redirect("orders_list")
    context = {
        "title": f"Delete order #{order.pk}?",
        "text": "The order and its items are removed for good.",
        "back": "orders_list",
    }
    return render(request, "dashboard/confirm_delete.html", context)
