from django.db.models import ProtectedError
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets
from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.response import Response

from dashboard.decorators import staff_required

from .models import Category, Product
from .serializers import CategorySerializer, ProductSerializer


class IsAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or bool(request.user and request.user.is_staff)


class KeepOrderHistoryMixin:
    """Products inside past orders cannot be deleted."""

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response({"error": "Used in past orders. Set is_active to false instead."}, status=409)


class CategoryViewSet(KeepOrderHistoryMixin, viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]


class ProductViewSet(KeepOrderHistoryMixin, viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter, filters.SearchFilter]
    filterset_fields = ["category", "price"]
    ordering_fields = ["price", "stock"]
    search_fields = ["name", "description"]
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        products = super().get_queryset()
        return products if self.request.user.is_staff else products.filter(is_active=True)


@staff_required
@require_POST
def ajax_add_category(request):
    """Used by the "Add" button on the product form."""
    name = request.POST.get("name", "").strip()
    if not name or len(name) > 100:
        return JsonResponse({"error": "Enter a name of up to 100 letters"}, status=400)
    category, _ = Category.objects.get_or_create(name=name)
    return JsonResponse({"id": category.id, "name": category.name})
