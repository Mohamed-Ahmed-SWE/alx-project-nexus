from decimal import Decimal

from django.contrib.auth.models import User
from django.db import models

from products.models import Product


class OrderQuerySet(models.QuerySet):
    def with_details(self):
        """Load the customer and the items together, not one query per order."""
        return self.select_related("user").prefetch_related("items__product__category")


class Order(models.Model):
    PENDING, PROCESSING, COMPLETED, CANCELLED = "Pending", "Processing", "Completed", "Cancelled"
    STATUS_CHOICES = [(status, status) for status in (PENDING, PROCESSING, COMPLETED, CANCELLED)]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="orders")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING)
    shipping = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0"))
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OrderQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.id} - {self.user.username} - {self.status}"

    @property
    def items_price(self):
        return sum((item.total_price for item in self.items.all()), Decimal("0"))

    @property
    def total_price(self):
        return self.items_price + self.shipping

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantity} × {self.product.name}"

    @property
    def total_price(self):
        return self.price * self.quantity
