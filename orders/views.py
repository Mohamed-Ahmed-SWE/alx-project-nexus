from rest_framework import status, viewsets
from rest_framework.permissions import SAFE_METHODS, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from carts.services import get_cart

from .models import Order, OrderItem
from .serializers import OrderItemSerializer, OrderSerializer
from .services import CheckoutError, checkout_cart


class IsStaffOrReadOnly(BasePermission):
    """Customers create orders through checkout only; staff can edit them."""

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or request.user.is_staff


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.prefetch_related("items")
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated, IsStaffOrReadOnly]

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.user.is_staff:
            return queryset
        return queryset.filter(user_id=self.request.user.pk)


class OrderItemViewSet(viewsets.ModelViewSet):
    queryset = OrderItem.objects.order_by("id")
    serializer_class = OrderItemSerializer
    permission_classes = [IsAuthenticated, IsStaffOrReadOnly]

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.user.is_staff:
            return queryset
        return queryset.filter(order__user_id=self.request.user.pk)


class CheckoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            order = checkout_cart(get_cart(request.user))
        except CheckoutError as error:
            return Response({"error": str(error)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
