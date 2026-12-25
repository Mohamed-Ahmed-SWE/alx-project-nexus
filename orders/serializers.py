from django.db import transaction
from rest_framework import serializers

from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ["id", "product", "quantity", "price"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True)
    total_price = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = Order
        fields = ["id", "user", "status", "shipping", "created_at", "updated_at", "items", "total_price"]
        read_only_fields = ["user"]

    @transaction.atomic
    def create(self, validated_data):
        items = validated_data.pop("items", [])
        order = Order.objects.create(user=self.context["request"].user, **validated_data)
        for item in items:
            OrderItem.objects.create(order=order, **item)
        return order

    @transaction.atomic
    def update(self, instance, validated_data):
        items = validated_data.pop("items", None)
        for name, value in validated_data.items():
            setattr(instance, name, value)
        instance.save()
        if items is not None:
            instance.items.all().delete()
            for item in items:
                OrderItem.objects.create(order=instance, **item)
        return instance
