import os
import secrets
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from orders.models import Order, OrderItem
from products.models import Category, Product

CATALOGUE = {
    "Laptops": [
        ("Ultrabook 14", "Light 14 inch laptop with 16 GB of memory.", "1199.00", 8),
        ("Gaming Laptop 16", "16 inch laptop with a dedicated graphics card.", "1799.00", 4),
        ("Study Laptop 15", "Simple 15 inch laptop for lessons and browsing.", "549.00", 25),
    ],
    "Phones": [
        ("Phone X", "6.1 inch screen, 256 GB of storage.", "899.00", 15),
        ("Phone Lite", "Small phone with a two day battery.", "349.00", 22),
        ("Phone Max", "6.7 inch screen and three cameras.", "1099.00", 11),
    ],
    "Audio": [
        ("Wireless Headphones", "Over-ear headphones with noise cancelling.", "199.00", 30),
        ("Bluetooth Speaker", "Water resistant speaker for trips.", "79.00", 3),
        ("Studio Microphone", "USB microphone for calls and recording.", "129.00", 14),
    ],
    "Accessories": [
        ("Mechanical Keyboard", "Compact keyboard with quiet switches.", "119.00", 12),
        ("Wireless Mouse", "Rechargeable mouse with a side wheel.", "59.00", 40),
        ("USB-C Hub", "Seven ports in one small hub.", "49.00", 0),
    ],
}
IMAGES = Path(__file__).parents[2] / "demo_images"
STATUSES = [Order.PENDING, Order.PROCESSING, Order.COMPLETED, Order.COMPLETED, Order.CANCELLED]


class Command(BaseCommand):
    help = "Fill an empty database with sample products, users and orders."

    @transaction.atomic
    def handle(self, *args, **options):
        if Product.objects.exists() or User.objects.exists():
            raise CommandError("The database already has data. Nothing was changed.")

        password = os.getenv("DEMO_PASSWORD") or secrets.token_urlsafe(9)
        User.objects.create_user(
            "demo_admin", "admin@example.com", password, is_staff=True, first_name="Mona", last_name="Adel"
        )
        customers = [
            User.objects.create_user(name, f"{name}@example.com", password, first_name=first, last_name=last)
            for name, first, last in (
                ("demo_customer", "Omar", "Samir"), ("laila", "Laila", "Hassan"), ("youssef", "Youssef", "Nabil"),
            )
        ]

        products = []
        for category_name, rows in CATALOGUE.items():
            category = Category.objects.create(name=category_name)
            for name, description, price, stock in rows:
                product = Product(
                    name=name, description=description, price=Decimal(price), stock=stock, category=category
                )
                file_name = f"{slugify(name)}.webp"
                with open(IMAGES / file_name, "rb") as image:
                    product.image.save(file_name, File(image))
                products.append(product)

        now = timezone.now()
        for number in range(24):
            order = Order.objects.create(
                user=customers[number % 3], status=STATUSES[number % 5], shipping=Decimal("5.00")
            )
            for step in range(1 + number % 2):
                product = products[(number * 5 + step * 3) % len(products)]
                OrderItem.objects.create(
                    order=order, product=product, quantity=1 + number % 3, price=product.price
                )
            # created_at is set automatically, so older dates need an update.
            Order.objects.filter(pk=order.pk).update(created_at=now - timedelta(days=number * 14))

        self.stdout.write(f"Created {len(products)} products, 4 users and 24 orders.")
        self.stdout.write("Staff login:    demo_admin")
        self.stdout.write("Customer login: demo_customer")
        if not os.getenv("DEMO_PASSWORD"):
            self.stdout.write(f"Password for both: {password}")
