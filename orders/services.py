from django.conf import settings
from django.db import transaction

from carts.models import Cart
from products.models import Product

from .models import Order, OrderItem


class CheckoutError(Exception):
    """The cart cannot be turned into an order."""


@transaction.atomic
def checkout_cart(cart):
    """Create an order from the cart, take the stock and empty the cart."""
    # Lock the cart so a double click cannot create two orders.
    cart = Cart.objects.select_for_update().get(pk=cart.pk)
    items = list(cart.items.all())
    if not items:
        raise CheckoutError("Cart is empty")

    # Lock the products, always in the same order, so the same unit is not sold twice.
    product_ids = [item.product_id for item in items]
    products = {
        product.pk: product
        for product in Product.objects.select_for_update().filter(pk__in=product_ids).order_by("pk")
    }

    order = Order.objects.create(user=cart.user, shipping=settings.SHIPPING_COST)
    for item in items:
        product = products[item.product_id]
        if not product.is_active or item.quantity > product.stock:
            raise CheckoutError(f"Not enough stock for {product.name}")
        OrderItem.objects.create(
            order=order, product=product, quantity=item.quantity, price=product.price
        )
        product.stock -= item.quantity
        product.save(update_fields=["stock"])

    cart.items.all().delete()
    return order
