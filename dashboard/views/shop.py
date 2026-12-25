import math

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Max, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from carts.models import CartItem
from carts.services import CartError, add_to_cart, get_cart, parse_quantity
from orders.services import CheckoutError, checkout_cart
from products.models import Product
from products.services import get_categories

SORTS = {
    "name": ("Name", ["name"]),
    "price-low": ("Price: low to high", ["price"]),
    "price-high": ("Price: high to low", ["-price"]),
    "newest": ("Newest", ["-created_at"]),
    "popular": ("Most popular", ["-sold", "name"]),
}


def filter_products(products, params):
    """Return the filtered products and the filters that were really used."""
    used = {
        "search": params.get("search", "").strip(),
        "category": params.get("category", "all"),
        "sort": params.get("sort") if params.get("sort") in SORTS else "name",
        "max_price": None,
    }
    if used["search"]:
        products = products.filter(name__icontains=used["search"])
    if used["category"] != "all":
        products = products.filter(category__name=used["category"])
    try:
        used["max_price"] = int(float(params.get("max_price", "")))
        products = products.filter(price__lte=used["max_price"])
    except (ValueError, OverflowError):
        pass
    if used["sort"] == "popular":
        products = products.annotate(sold=Sum("orderitem__quantity", default=0))
    return products.order_by(*SORTS[used["sort"]][1]), used


@login_required
def shop_view(request):
    if request.method == "POST":
        product = get_object_or_404(Product, id=request.POST.get("product_id") or 0, is_active=True)
        try:
            quantity = parse_quantity(request.POST.get("quantity", 1))
            add_to_cart(request.user, product, quantity)
            messages.success(request, f"{product.name} was added to your cart.")
        except CartError as error:
            messages.error(request, str(error))
        return redirect(request.get_full_path())

    available = Product.objects.filter(stock__gt=0, is_active=True)
    highest_price = math.ceil(available.aggregate(price=Max("price"))["price"] or 0)
    products, used = filter_products(available.select_related("category"), request.GET)
    context = {
        "page_obj": Paginator(products, 12).get_page(request.GET.get("page")),
        "categories": get_categories(),
        "sorts": [(value, label) for value, (label, _) in SORTS.items()],
        "highest_price": highest_price,
        "used": used,
    }
    return render(request, "dashboard/shop.html", context)


@login_required
def cart_page(request):
    cart = get_cart(request.user)
    items = cart.items.select_related("product__category").order_by("id")
    return render(request, "dashboard/cart.html", {"cart": cart, "items": items})


@login_required
@require_POST
def checkout(request):
    try:
        order = checkout_cart(get_cart(request.user))
    except CheckoutError as error:
        messages.error(request, str(error))
        return redirect("cart_page")
    messages.success(request, f"Thank you. Order #{order.pk} was placed.")
    return redirect("order_detail", pk=order.pk)


@login_required
@require_POST
def clear_cart(request):
    get_cart(request.user).items.all().delete()
    messages.success(request, "Your cart is empty now.")
    return redirect("cart_page")


@login_required
@require_POST
def remove_from_cart(request, item_id):
    get_object_or_404(CartItem, id=item_id, cart__user=request.user).delete()
    messages.success(request, "Item removed.")
    return redirect("cart_page")
