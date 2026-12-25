"""Sales numbers, calculated by the database. Cancelled orders are not sales."""
from decimal import Decimal

from django.db.models import DecimalField, F, Sum
from django.db.models.functions import ExtractMonth

from .models import Order, OrderItem

LINE_TOTAL = Sum(
    F("price") * F("quantity"),
    default=Decimal("0"),
    output_field=DecimalField(max_digits=14, decimal_places=2),
)


def total_sales(orders):
    paid = orders.exclude(status=Order.CANCELLED)
    items = OrderItem.objects.filter(order__in=paid.order_by()).aggregate(total=LINE_TOTAL)["total"]
    shipping = paid.aggregate(total=Sum("shipping", default=Decimal("0")))["total"]
    return items + shipping


def sales_by_month(year):
    """Twelve product totals, January to December."""
    rows = (
        OrderItem.objects.filter(order__created_at__year=year)
        .exclude(order__status=Order.CANCELLED)
        .annotate(month=ExtractMonth("order__created_at"))
        .values("month")
        .annotate(total=LINE_TOTAL)
    )
    totals = {row["month"]: float(row["total"]) for row in rows}
    return [totals.get(month, 0) for month in range(1, 13)]


def revenue_by_category(orders):
    return (
        OrderItem.objects.filter(order__in=orders.exclude(status=Order.CANCELLED).order_by())
        .values("product__category__name")
        .annotate(total=LINE_TOTAL)
        .order_by("-total")
    )
