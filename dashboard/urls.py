from django.contrib.auth import views as auth_views
from django.urls import path

from .views import account, orders, products, reports, shop, users

urlpatterns = [
    path("", reports.admin_dashboard, name="dashboard_home"),
    path("reports/", reports.reports_view, name="reports_view"),

    path("users/", users.users_list, name="users_list"),
    path("users/<int:pk>/role/", users.user_update_role, name="user_update_role"),
    path("users/<int:pk>/delete/", users.admin_user_delete, name="admin_user_delete"),

    path("login/", account.LoginView.as_view(), name="login"),
    path("logout/", account.logout_view, name="logout"),
    path("signup/", account.signup_view, name="signup"),
    path("profile/", account.profile, name="profile"),
    path("settings/", account.settings, name="settings"),
    path("settings/delete-account/", account.account_delete, name="account_delete"),
    path("password/change/", account.password_change, name="password_change"),
    path("password/reset/", auth_views.PasswordResetView.as_view(
        template_name="dashboard/auth_form.html",
        extra_context={
            "title": "Reset your password",
            "text": "Enter your email. If it belongs to an account, we send a reset link.",
            "button": "Send reset link",
        },
    ), name="password_reset"),
    path("password/reset/sent/", auth_views.PasswordResetDoneView.as_view(
        template_name="dashboard/auth_form.html",
        extra_context={
            "title": "Check your email",
            "text": "If the address belongs to an account, a reset link is on its way.",
        },
    ), name="password_reset_done"),
    path("password/reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name="dashboard/auth_form.html",
        extra_context={"title": "Choose a new password", "button": "Save password"},
    ), name="password_reset_confirm"),
    path("password/reset/complete/", auth_views.PasswordResetCompleteView.as_view(
        template_name="dashboard/auth_form.html",
        extra_context={"title": "Password changed", "text": "You can log in with your new password."},
    ), name="password_reset_complete"),

    path("products/", products.products_list, name="products_list"),
    path("products/create/", products.product_create, name="product_create"),
    path("products/<int:pk>/update/", products.product_update, name="product_update"),
    path("products/<int:pk>/delete/", products.product_delete, name="product_delete"),

    path("orders/", orders.orders_list, name="orders_list"),
    path("orders/<int:pk>/", orders.order_detail, name="order_detail"),
    path("orders/<int:pk>/update/", orders.order_update, name="order_update"),
    path("orders/<int:pk>/delete/", orders.order_delete, name="order_delete"),
    path("orders/export/csv/", reports.export_orders_csv, name="export_orders_csv"),

    path("shop/", shop.shop_view, name="shop"),
    path("cart/", shop.cart_page, name="cart_page"),
    path("cart/checkout/", shop.checkout, name="cart_checkout"),
    path("cart/clear/", shop.clear_cart, name="clear_cart"),
    path("cart/remove/<int:item_id>/", shop.remove_from_cart, name="remove_from_cart"),
]
