from django.urls import path

from .views import AddToCartView, CartDetailView, RemoveFromCartView, update_cart_quantity

urlpatterns = [
    path("cart/", CartDetailView.as_view(), name="cart-detail"),
    path("cart/add/", AddToCartView.as_view(), name="add-to-cart"),
    path("cart/remove/<int:product_id>/", RemoveFromCartView.as_view(), name="remove-from-cart"),
    path("cart/update-quantity/", update_cart_quantity, name="update-cart-quantity"),
]
