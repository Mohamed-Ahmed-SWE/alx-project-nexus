from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from dashboard.decorators import staff_required
from products.forms import ProductForm
from products.models import LOW_STOCK, Product
from products.services import get_categories

STOCK_FILTERS = {
    "inStock": Q(stock__gt=LOW_STOCK),
    "lowStock": Q(stock__gt=0, stock__lte=LOW_STOCK),
    "outOfStock": Q(stock=0),
}


@staff_required
def products_list(request):
    products = Product.objects.select_related("category")
    search = request.GET.get("search", "").strip()
    category = request.GET.get("category", "")
    stock = request.GET.get("stock", "")
    if search:
        products = products.filter(name__icontains=search)
    if category:
        products = products.filter(category__name=category)
    if stock in STOCK_FILTERS:
        products = products.filter(STOCK_FILTERS[stock])
    counts = products.aggregate(
        in_stock=Count("pk", filter=STOCK_FILTERS["inStock"]),
        low_stock=Count("pk", filter=STOCK_FILTERS["lowStock"]),
        out_of_stock=Count("pk", filter=STOCK_FILTERS["outOfStock"]),
    )
    context = {
        "page_obj": Paginator(products, 10).get_page(request.GET.get("page")),
        "categories": get_categories(),
        "search": search,
        "category": category,
        "stock": stock,
        **counts,
    }
    return render(request, "dashboard/products.html", context)


def save_product(request, product=None):
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if form.is_valid():
        form.save()
        messages.success(request, "Product saved.")
        return redirect("products_list")
    return render(request, "dashboard/product_form.html", {"form": form, "product": product})


@staff_required
def product_create(request):
    return save_product(request)


@staff_required
def product_update(request, pk):
    return save_product(request, get_object_or_404(Product, pk=pk))


@staff_required
@require_POST
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    try:
        product.delete()
    except ProtectedError:
        messages.error(request, f"{product.name} is part of past orders. Hide it from the shop instead.")
    else:
        messages.success(request, "Product deleted.")
    return redirect("products_list")
