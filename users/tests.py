from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient


class RegisterTests(TestCase):
    def register(self, password):
        payload = {"username": "alice", "email": "alice@example.com", "password": password}
        return APIClient().post("/api/users/signup/", payload, format="json")

    def test_weak_password_is_rejected(self):
        self.assertEqual(self.register("123").status_code, 400)
        self.assertFalse(User.objects.exists())

    def test_register_then_login(self):
        response = self.register("S3cure-pass!")
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)
        login = APIClient().post(
            "/api/auth/login/", {"username": "alice", "password": "S3cure-pass!"}, format="json"
        )
        self.assertIn("access", login.data)

    def test_old_signup_address_opens_the_signup_page(self):
        self.assertRedirects(self.client.get("/signup/"), reverse("signup"))

    def test_profile_needs_login(self):
        self.assertEqual(APIClient().get("/api/users/me/").status_code, 401)


class LoginLimitTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        User.objects.create_user("alice", password="S3cure-pass!")
        User.objects.create_user("bob", password="S3cure-pass!")

    def login(self, username="alice", password="S3cure-pass!", address="10.0.0.1"):
        data = {"username": username, "password": password}
        return self.client.post(reverse("login"), data, REMOTE_ADDR=address).status_code

    def test_login_is_blocked_after_five_wrong_tries(self):
        for _ in range(5):
            self.assertEqual(self.login(password="wrong"), 200)
        self.assertEqual(self.login(), 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        api = APIClient().post(
            "/api/auth/login/", {"username": "alice", "password": "S3cure-pass!"}, REMOTE_ADDR="10.0.0.1"
        )
        self.assertEqual(api.status_code, 401)

    def test_other_users_and_addresses_are_not_blocked(self):
        for _ in range(5):
            self.login(password="wrong")
        self.assertEqual(self.login(username="bob"), 302)
        self.assertEqual(self.login(address="10.0.0.2"), 302)

    def test_correct_login_clears_the_count(self):
        for _ in range(4):
            self.login(password="wrong")
        self.assertEqual(self.login(), 302)
        self.login(password="wrong")
        self.assertEqual(self.login(), 302)


class PasswordResetTests(TestCase):
    def test_reset_link_changes_the_password(self):
        user = User.objects.create_user("alice", "alice@example.com", "S3cure-pass!")
        self.client.post(reverse("password_reset"), {"email": user.email})
        link = next(line for line in mail.outbox[0].body.splitlines() if "/password/reset/" in line)
        page = self.client.get(link, follow=True)
        new = {"new_password1": "An0ther-pass!", "new_password2": "An0ther-pass!"}
        self.assertRedirects(
            self.client.post(page.redirect_chain[-1][0], new), reverse("password_reset_complete")
        )
        user.refresh_from_db()
        self.assertTrue(user.check_password("An0ther-pass!"))
        self.assertContains(self.client.get(link, follow=True), "This link does not work")

    def test_unknown_email_gets_the_same_answer(self):
        response = self.client.post(reverse("password_reset"), {"email": "nobody@example.com"})
        self.assertRedirects(response, reverse("password_reset_done"))
        self.assertEqual(mail.outbox, [])
