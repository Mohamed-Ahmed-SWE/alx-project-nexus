from django.contrib.auth.models import User
from django.db import connection
from django.test import Client, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from carts.models import Cart, CartItem
from orders.models import Order, OrderItem
from products.models import Category, Product


class DashboardTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("alice", password="S3cure-pass!")
        self.admin = User.objects.create_user("boss", password="S3cure-pass!", is_staff=True)
        self.category = Category.objects.create(name="Phones")
        self.product = Product.objects.create(name="Phone", price="100.00", stock=5, category=self.category)
        self.shop = Client(raise_request_exception=False)
        self.shop.force_login(self.user)
        self.staff = Client(raise_request_exception=False)
        self.staff.force_login(self.admin)

    def test_customer_pages_open(self):
        for name in ("shop", "cart_page", "orders_list", "profile", "settings"):
            self.assertEqual(self.shop.get(reverse(name)).status_code, 200, name)

    def test_staff_pages_open(self):
        order = Order.objects.create(user=self.user)
        for name in ("dashboard_home", "reports_view", "users_list", "products_list", "product_create", "orders_list"):
            self.assertEqual(self.staff.get(reverse(name)).status_code, 200, name)
        for name, pk in (("order_detail", order.pk), ("order_delete", order.pk), ("product_update", self.product.pk)):
            self.assertEqual(self.staff.get(reverse(name, args=[pk])).status_code, 200, name)

    def test_customer_cannot_open_staff_pages(self):
        for name in ("dashboard_home", "users_list", "products_list", "export_orders_csv"):
            self.assertEqual(self.shop.get(reverse(name)).status_code, 302, name)

    def test_every_shop_sort_works(self):
        for sort in ("name", "price-low", "price-high", "newest", "popular"):
            self.assertEqual(self.shop.get(reverse("shop"), {"sort": sort}).status_code, 200, sort)

    def test_shop_rejects_bad_quantity(self):
        for quantity in ("-2", "0", "abc"):
            response = self.shop.post(reverse("shop"), {"product_id": self.product.id, "quantity": quantity})
            self.assertEqual(response.status_code, 302, quantity)
        self.assertEqual(CartItem.objects.count(), 0)

    def test_shop_hides_inactive_products(self):
        Product.objects.filter(pk=self.product.pk).update(is_active=False)
        self.assertEqual(len(self.shop.get(reverse("shop")).context["page_obj"]), 0)

    def test_get_does_not_delete_product(self):
        self.staff.get(reverse("product_delete", args=[self.product.pk]))
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())
        self.staff.post(reverse("product_delete", args=[self.product.pk]))
        self.assertFalse(Product.objects.filter(pk=self.product.pk).exists())

    def test_get_does_not_clear_cart(self):
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, product=self.product)
        self.shop.get(reverse("clear_cart"))
        self.assertEqual(cart.items.count(), 1)
        self.shop.post(reverse("clear_cart"))
        self.assertEqual(cart.items.count(), 0)

    def test_users_page_deletes_the_chosen_user(self):
        page = self.staff.get(reverse("users_list")).content.decode()
        self.assertIn(reverse("admin_user_delete", args=[self.user.pk]), page)

    def test_cart_page_calls_an_existing_url(self):
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, product=self.product)
        page = self.shop.get(reverse("cart_page")).content.decode()
        self.assertIn(reverse("update-cart-quantity"), page)
        self.assertNotIn("/api/cart/update-quantity/", page)

    def add_orders(self, count):
        for _ in range(count):
            order = Order.objects.create(user=self.user, shipping="5.00")
            OrderItem.objects.create(order=order, product=self.product, price="100.00")

    def count_queries(self, url):
        with CaptureQueriesContext(connection) as queries:
            self.staff.get(url)
        return len(queries)

    def test_more_orders_do_not_need_more_queries(self):
        for name in ("dashboard_home", "orders_list", "reports_view", "export_orders_csv"):
            with self.subTest(name):
                self.add_orders(1)
                before = self.count_queries(reverse(name))
                self.add_orders(4)
                self.assertEqual(self.count_queries(reverse(name)), before)

    def test_sales_do_not_count_cancelled_orders(self):
        self.add_orders(2)
        Order.objects.filter(pk=Order.objects.first().pk).update(status=Order.CANCELLED)
        self.assertEqual(self.staff.get(reverse("reports_view")).context["total_sales"], 105)

    def test_customer_opens_only_own_orders_and_cannot_change_them(self):
        order = Order.objects.create(user=self.admin)
        self.assertEqual(self.shop.get(reverse("order_detail", args=[order.pk])).status_code, 404)
        own = Order.objects.create(user=self.user)
        self.shop.post(reverse("order_update", args=[own.pk]), {"status": "Completed"})
        own.refresh_from_db()
        self.assertEqual(own.status, Order.PENDING)

    def test_product_in_an_order_stays(self):
        self.add_orders(1)
        page = self.staff.post(reverse("product_delete", args=[self.product.pk]), follow=True)
        self.assertContains(page, "is part of past orders")
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())

    def test_staff_cannot_touch_a_superuser_or_themselves(self):
        root = User.objects.create_superuser("root", password="S3cure-pass!")
        for account in (root, self.admin):
            self.staff.post(reverse("user_update_role", args=[account.pk]), {"role": "user"})
            self.staff.post(reverse("admin_user_delete", args=[account.pk]))
            account.refresh_from_db()
            self.assertTrue(account.is_staff)

    def test_logout_needs_post(self):
        self.assertEqual(self.shop.get(reverse("logout")).status_code, 405)
        self.shop.post(reverse("logout"))
        self.assertEqual(self.shop.get(reverse("shop")).status_code, 302)

    def test_account_delete_asks_first(self):
        self.shop.get(reverse("account_delete"))
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())
        self.shop.post(reverse("account_delete"))
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
