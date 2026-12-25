import json

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from products.models import Product

from .models import Cart, CartItem
from .serializers import CartItemSerializer, CartSerializer
from .services import CartError, add_to_cart, get_cart, parse_quantity, set_quantity


class CartDetailView(generics.RetrieveAPIView):
    serializer_class = CartSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        cart = get_cart(self.request.user)
        return Cart.objects.prefetch_related("items__product").get(pk=cart.pk)


class AddToCartView(generics.GenericAPIView):
    serializer_class = CartItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            product_id = parse_quantity(request.data.get("product"))
        except CartError:
            return Response({"error": "Choose a product"}, status=400)
        product = get_object_or_404(Product, id=product_id, is_active=True)
        try:
            item = add_to_cart(request.user, product, parse_quantity(request.data.get("quantity", 1)))
        except CartError as error:
            return Response({"error": str(error)}, status=400)
        return Response(self.get_serializer(item).data)


class RemoveFromCartView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, product_id):
        get_object_or_404(CartItem, cart__user=request.user, product_id=product_id).delete()
        return Response({"success": "Item removed"})


@login_required
@require_POST
def update_cart_quantity(request):
    """Used by the cart page when the quantity changes."""
    try:
        data = json.loads(request.body)
        item_id = parse_quantity(data.get("item_id"))
        quantity = parse_quantity(data.get("quantity"))
        item = get_object_or_404(
            CartItem.objects.select_related("product", "cart"), id=item_id, cart__user=request.user
        )
        set_quantity(item, quantity)
    except (AttributeError, ValueError):
        return JsonResponse({"success": False, "error": "Invalid request"}, status=400)
    except CartError as error:
        return JsonResponse({"success": False, "error": str(error)}, status=400)
    return JsonResponse({
        "success": True,
        "item_total": item.total_price(),
        "subtotal": item.cart.total_price(),
        "total": item.cart.total_with_shipping,
        "count": sum(entry.quantity for entry in item.cart.items.all()),
    })
