from django import forms

from .models import Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "name", "category", "price", "stock", "brand",
            "weight", "description", "image", "is_active",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "price": forms.NumberInput(attrs={"min": "0.01", "step": "0.01"}),
            "weight": forms.NumberInput(attrs={"min": "0", "step": "0.01"}),
        }
        labels = {"price": "Price ($)", "weight": "Weight (kg)", "is_active": "Show in the shop"}
        help_texts = {"weight": ""}
