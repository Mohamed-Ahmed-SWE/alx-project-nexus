from django.db.models import Sum

from carts.models import CartItem


def cart_count(request):
    """Number of units shown on the cart link."""
    if not request.user.is_authenticated:
        return {}
    items = CartItem.objects.filter(cart__user=request.user)
    return {"cart_count": items.aggregate(total=Sum("quantity", default=0))["total"]}
