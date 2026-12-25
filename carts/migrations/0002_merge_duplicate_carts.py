from django.db import migrations


def merge_carts(apps, schema_editor):
    """Keep one cart per user and one row per product, so the next migration can require it."""
    Cart = apps.get_model("carts", "Cart")
    kept = {}
    for cart in Cart.objects.order_by("pk"):
        main = kept.setdefault(cart.user_id, cart)
        rows = {}
        if main.pk != cart.pk:
            rows = {item.product_id: item for item in main.items.all()}
        for item in cart.items.order_by("pk"):
            first = rows.get(item.product_id)
            if first is None:
                item.cart = main
                item.save()
                rows[item.product_id] = item
            else:
                first.quantity += item.quantity
                first.save()
                item.delete()
        if main.pk != cart.pk:
            cart.delete()


class Migration(migrations.Migration):
    dependencies = [("carts", "0001_initial"), ("products", "0001_initial")]
    operations = [migrations.RunPython(merge_carts, migrations.RunPython.noop)]
