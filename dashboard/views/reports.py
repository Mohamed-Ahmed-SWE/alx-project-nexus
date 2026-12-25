import csv
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from dashboard.decorators import staff_required
from orders import reports
from orders.models import Order
from products.models import Product

PERIODS = {"all": "All time", "day": "Today", "week": "Last 7 days", "month": "This month"}


def period_start(period):
    today = timezone.localdate()
    return {
        "day": today,
        "week": today - timedelta(days=7),
        "month": today.replace(day=1),
    }.get(period)


@staff_required
def admin_dashboard(request):
    period = request.GET.get("period", "all")
    if period not in PERIODS:
        period = "all"
    orders = Order.objects.all()
    start = period_start(period)
    if start:
        orders = orders.filter(created_at__date__gte=start)
    revenue = reports.revenue_by_category(orders)
    context = {
        "periods": PERIODS.items(),
        "period": period,
        "users_count": User.objects.count(),
        "products_count": Product.objects.count(),
        "orders_count": orders.count(),
        "total_sales": reports.total_sales(orders),
        "recent_orders": orders.with_details()[:5],
        "year": timezone.localdate().year,
        "sales_by_month": reports.sales_by_month(timezone.localdate().year),
        "revenue": {
            "labels": [row["product__category__name"] for row in revenue],
            "values": [float(row["total"]) for row in revenue],
        },
    }
    return render(request, "dashboard/admin_dashboard.html", context)


@staff_required
def reports_view(request):
    orders = Order.objects.with_details()
    context = {
        "page_obj": Paginator(orders, 20).get_page(request.GET.get("page")),
        "total_sales": reports.total_sales(Order.objects.all()),
    }
    return render(request, "dashboard/reports.html", context)


@staff_required
def export_orders_csv(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="orders.csv"'
    writer = csv.writer(response)
    writer.writerow(["ID", "Customer", "Date", "Total", "Status"])
    for order in Order.objects.with_details():
        writer.writerow([
            order.id,
            order.user.username,
            order.created_at.strftime("%Y-%m-%d"),
            order.total_price,
            order.status,
        ])
    return response
