from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from carts.models import Cart, CartItem
from products.models import Category, Product

from .models import Order, OrderItem


class OrderBaseTestCase(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", password="S3cure-pass!")
        self.bob = User.objects.create_user("bob", password="S3cure-pass!")
        self.admin = User.objects.create_user("boss", password="S3cure-pass!", is_staff=True)
        category = Category.objects.create(name="Phones")
        self.product = Product.objects.create(name="Phone", price="100.00", stock=5, category=category)
        self.bob_order = Order.objects.create(user=self.bob)
        self.bob_item = OrderItem.objects.create(
            order=self.bob_order, product=self.product, quantity=1, price="100.00"
        )
        self.api = APIClient()


class OrderApiAccessTests(OrderBaseTestCase):
    def test_anonymous_is_rejected(self):
        self.assertEqual(self.api.get("/api/orders/orders/").status_code, 401)

    def test_user_does_not_see_orders_of_others(self):
        self.api.force_authenticate(self.alice)
        self.assertEqual(self.api.get("/api/orders/orders/").data["count"], 0)
        self.assertEqual(self.api.get(f"/api/orders/orders/{self.bob_order.id}/").status_code, 404)
        self.assertEqual(self.api.get("/api/orders/order-items/").data["count"], 0)

    def test_user_sees_own_orders(self):
        self.api.force_authenticate(self.bob)
        self.assertEqual(self.api.get("/api/orders/orders/").data["count"], 1)

    def test_staff_sees_all_orders(self):
        self.api.force_authenticate(self.admin)
        self.assertEqual(self.api.get("/api/orders/orders/").data["count"], 1)

    def test_user_cannot_change_status_or_price(self):
        self.api.force_authenticate(self.bob)
        order_url = f"/api/orders/orders/{self.bob_order.id}/"
        item_url = f"/api/orders/order-items/{self.bob_item.id}/"
        self.assertEqual(self.api.patch(order_url, {"status": "Completed"}, format="json").status_code, 403)
        self.assertEqual(self.api.patch(item_url, {"price": "0.01"}, format="json").status_code, 403)
        self.assertEqual(self.api.delete(order_url).status_code, 403)

    def test_user_cannot_create_order_with_own_price(self):
        self.api.force_authenticate(self.alice)
        payload = {"items": [{"product": self.product.id, "quantity": 1, "price": "0.01"}]}
        self.assertEqual(self.api.post("/api/orders/orders/", payload, format="json").status_code, 403)

    def test_staff_can_update_status(self):
        self.api.force_authenticate(self.admin)
        url = f"/api/orders/orders/{self.bob_order.id}/"
        self.assertEqual(self.api.patch(url, {"status": "Completed"}, format="json").status_code, 200)


class CheckoutTests(OrderBaseTestCase):
    def fill_cart(self, quantity):
        cart = Cart.objects.create(user=self.alice)
        CartItem.objects.create(cart=cart, product=self.product, quantity=quantity)

    def test_api_checkout_reduces_stock_and_empties_cart(self):
        self.fill_cart(2)
        self.api.force_authenticate(self.alice)
        self.assertEqual(self.api.post("/api/orders/checkout/").status_code, 201)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(CartItem.objects.count(), 0)

    def test_api_checkout_refuses_more_than_stock(self):
        self.fill_cart(6)
        self.api.force_authenticate(self.alice)
        self.assertEqual(self.api.post("/api/orders/checkout/").status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)
        self.assertEqual(Order.objects.filter(user=self.alice).count(), 0)
        self.assertEqual(CartItem.objects.count(), 1)

    def test_api_checkout_with_empty_cart(self):
        self.api.force_authenticate(self.alice)
        self.assertEqual(self.api.post("/api/orders/checkout/").status_code, 400)

    def test_site_checkout_refuses_more_than_stock(self):
        self.fill_cart(6)
        self.client.force_login(self.alice)
        self.assertEqual(self.client.post(reverse("cart_checkout")).status_code, 302)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 5)
        self.assertFalse(Order.objects.filter(user=self.alice).exists())

    def test_order_keeps_the_shipping_cost(self):
        self.fill_cart(2)
        self.api.force_authenticate(self.alice)
        self.assertEqual(self.api.post("/api/orders/checkout/").data["total_price"], "205.00")

    def test_second_checkout_does_not_create_another_order(self):
        self.fill_cart(2)
        self.client.force_login(self.alice)
        self.client.post(reverse("cart_checkout"))
        self.client.post(reverse("cart_checkout"))
        self.assertEqual(Order.objects.filter(user=self.alice).count(), 1)

    def test_site_checkout_reduces_stock(self):
        self.fill_cart(2)
        self.client.force_login(self.alice)
        self.assertEqual(self.client.post(reverse("cart_checkout")).status_code, 302)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)
