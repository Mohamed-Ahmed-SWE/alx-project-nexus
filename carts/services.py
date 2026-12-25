"""Cart rules shared by the website and the API."""
from django.db import transaction

from products.models import Product

from .models import Cart, CartItem


class CartError(Exception):
    """The cart cannot be changed this way."""


def get_cart(user):
    return Cart.objects.get_or_create(user=user)[0]


def parse_quantity(value):
    try:
        quantity = int(value)
    except (TypeError, ValueError):
        quantity = 0
    if quantity < 1:
        raise CartError("Quantity must be a positive number")
    return quantity


def check_stock(product, quantity):
    if quantity > product.stock:
        raise CartError(f"Only {product.stock} in stock")


@transaction.atomic
def add_to_cart(user, product, quantity):
    # Lock the product so two clicks at once are counted one after the other.
    product = Product.objects.select_for_update().get(pk=product.pk)
    cart = get_cart(user)
    item = CartItem.objects.filter(cart=cart, product=product).first()
    if item is None:
        item = CartItem(cart=cart, product=product, quantity=0)
    check_stock(product, item.quantity + quantity)
    item.quantity += quantity
    item.save()
    return item


def set_quantity(item, quantity):
    check_stock(item.product, quantity)
    item.quantity = quantity
    item.save(update_fields=["quantity"])
    return item
