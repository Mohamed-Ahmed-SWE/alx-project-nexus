import json

from django.contrib.auth.models import User
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse
from rest_framework.test import APIClient

from products.models import Category, Product

from .models import Cart, CartItem


class CartTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("alice", password="S3cure-pass!")
        category = Category.objects.create(name="Phones")
        self.product = Product.objects.create(name="Phone", price="100.00", stock=5, category=category)
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def add(self, **data):
        return self.api.post("/api/carts/cart/add/", {"product": self.product.id, **data}, format="json")

    def test_first_add_uses_requested_quantity(self):
        self.assertEqual(self.add(quantity=1).data["quantity"], 1)
        self.assertEqual(self.add(quantity=2).data["quantity"], 3)

    def test_invalid_quantity_is_rejected(self):
        for quantity in (0, -3, "abc"):
            self.assertEqual(self.add(quantity=quantity).status_code, 400, quantity)
        self.assertEqual(CartItem.objects.count(), 0)

    def test_cannot_add_more_than_stock(self):
        self.assertEqual(self.add(quantity=6).status_code, 400)

    def test_update_quantity_needs_login(self):
        response = Client(raise_request_exception=False).post(
            "/api/carts/cart/update-quantity/", json.dumps({"item_id": 1, "quantity": 1}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 302)

    def test_checkout_needs_login(self):
        response = Client(raise_request_exception=False).post(reverse("cart_checkout"))
        self.assertEqual(response.status_code, 302)

    def test_update_quantity_respects_stock(self):
        cart = Cart.objects.create(user=self.user)
        item = CartItem.objects.create(cart=cart, product=self.product, quantity=1)
        self.client.force_login(self.user)
        for quantity, status in ((3, 200), (99, 400)):
            response = self.client.post(
                "/api/carts/cart/update-quantity/",
                json.dumps({"item_id": item.id, "quantity": quantity}),
                content_type="application/json",
            )
            self.assertEqual(response.status_code, status)
            if status == 200:
                self.assertEqual(response.json()["subtotal"], "300.00")
                self.assertEqual(response.json()["total"], "305.00")
        item.refresh_from_db()
        self.assertEqual(item.quantity, 3)


class MergeCartsMigrationTests(TransactionTestCase):
    def migrate(self, name):
        executor = MigrationExecutor(connection)
        executor.migrate([("carts", name)])
        return executor.loader.project_state([("carts", name)]).apps

    def test_old_duplicate_carts_are_merged(self):
        apps = self.migrate("0001_initial")
        user = User.objects.create_user("alice")
        category = Category.objects.create(name="Phones")
        phone, case = (Product.objects.create(name=name, price="1.00", category=category) for name in ("Phone", "Case"))
        OldCart, OldItem = apps.get_model("carts", "Cart"), apps.get_model("carts", "CartItem")
        first, second = (OldCart.objects.create(user_id=user.pk) for _ in range(2))
        for cart, product, quantity in ((first, phone, 1), (first, phone, 2), (second, phone, 3), (second, case, 1)):
            OldItem.objects.create(cart=cart, product_id=product.pk, quantity=quantity)

        self.migrate("0003_stricter_rules")
        cart = Cart.objects.get(user=user)
        self.assertEqual(dict(cart.items.values_list("product__name", "quantity")), {"Phone": 6, "Case": 1})
