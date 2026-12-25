from django import template

register = template.Library()

ICONS = {
    "Laptops": "fa-laptop",
    "Phones": "fa-mobile-screen",
    "Audio": "fa-headphones",
    "Accessories": "fa-keyboard",
}


@register.filter
def category_icon(category):
    """Icon for products that have no photo."""
    return ICONS.get(category.name, "fa-box")
