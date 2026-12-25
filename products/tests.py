from io import StringIO
from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.management import CommandError, call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from orders.models import Order, OrderItem

from .models import Category, Product
from .services import get_categories


class ProductTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("alice", password="S3cure-pass!")
        self.admin = User.objects.create_user("boss", password="S3cure-pass!", is_staff=True)
        self.category = Category.objects.create(name="Phones")
        Product.objects.create(name="Phone", price="100.00", stock=5, category=self.category)

    def test_catalogue_is_public_but_read_only(self):
        api = APIClient()
        self.assertEqual(api.get("/api/products/products/").data["count"], 1)
        api.force_authenticate(self.user)
        self.assertEqual(api.post("/api/products/categories/", {"name": "New"}, format="json").status_code, 403)

    def test_only_staff_can_add_category_from_dashboard(self):
        url = "/api/products/ajax/add-category/"
        self.client.force_login(self.user)
        self.client.post(url, {"name": "Hacked"})
        self.assertFalse(Category.objects.filter(name="Hacked").exists())
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(url, {"name": "Laptops"}).status_code, 200)

    def test_add_category_is_csrf_protected(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        self.assertEqual(client.post("/api/products/ajax/add-category/", {"name": "X"}).status_code, 403)

    def test_hidden_products_are_only_visible_to_staff(self):
        Product.objects.update(is_active=False)
        api = APIClient()
        self.assertEqual(api.get("/api/products/products/").data["count"], 0)
        api.force_authenticate(self.admin)
        self.assertEqual(api.get("/api/products/products/").data["count"], 1)

    def test_product_in_an_order_cannot_be_deleted(self):
        product = Product.objects.get()
        OrderItem.objects.create(order=Order.objects.create(user=self.user), product=product, price="100.00")
        api = APIClient()
        api.force_authenticate(self.admin)
        self.assertEqual(api.delete(f"/api/products/products/{product.pk}/").status_code, 409)
        self.assertEqual(api.delete(f"/api/products/categories/{self.category.pk}/").status_code, 409)

    def test_negative_price_is_rejected(self):
        self.client.force_login(self.admin)
        data = {"name": "Free", "category": self.category.pk, "price": "-1", "stock": 1}
        self.assertContains(self.client.post(reverse("product_create"), data), "field-error")
        self.assertEqual(Product.objects.count(), 1)

    def test_new_category_appears_at_once(self):
        cache.clear()
        self.assertEqual(len(get_categories()), 1)
        Category.objects.create(name="Audio")
        self.assertEqual(len(get_categories()), 2)


class SeedTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        settings = override_settings(MEDIA_ROOT=folder.name)
        settings.enable()
        self.addCleanup(settings.disable)

    def test_product_photos_open(self):
        call_command("seed_demo", stdout=StringIO())
        response = self.client.get(Product.objects.first().image.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/webp")
        self.assertTrue(b"".join(response.streaming_content))

    def test_seed_fills_an_empty_database_once(self):
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual((Product.objects.count(), Order.objects.count()), (12, 24))
        with self.assertRaises(CommandError):
            call_command("seed_demo", stdout=StringIO())
        self.assertEqual(Product.objects.count(), 12)
