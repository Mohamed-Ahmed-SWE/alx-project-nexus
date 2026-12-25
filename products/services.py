from django.core.cache import cache

from .models import Category

CATEGORIES_KEY = "categories"


def get_categories():
    """Categories are read on every shop page and rarely change."""
    return cache.get_or_set(CATEGORIES_KEY, lambda: list(Category.objects.all()), 300)
