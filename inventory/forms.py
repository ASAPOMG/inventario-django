from django import forms

from .models import Categoria, Producto, Proveedor, Transaccion


class ProveedorForm(forms.ModelForm):
    class Meta:
        model = Proveedor
        fields = ["nombre", "direccion", "telefono", "email"]


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ["nombre"]


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = [
            "nombre",
            "categoria",
            "codigo_barras",
            "precio",
            "cantidad",
            "stock_minimo",
            "descripcion",
        ]
        labels = {
            "categoria": "Categoría",
            "codigo_barras": "Código de barras (opcional)",
            "cantidad": "Existencias iniciales",
            "stock_minimo": "Stock mínimo",
            "descripcion": "Descripción (opcional)",
        }
        widgets = {"descripcion": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            # Los cambios de existencias pasan por el registro de movimientos.
            self.fields.pop("cantidad")


class TransaccionForm(forms.Form):
    operacion = forms.UUIDField(widget=forms.HiddenInput)
    tipo = forms.ChoiceField(choices=Transaccion.TIPO_TRANSACCION)
    producto = forms.ModelChoiceField(
        queryset=Producto.objects.all(),
        required=False,
        empty_label="Selecciona o usa el código de barras",
        label="Producto",
    )
    codigo_barras = forms.CharField(
        max_length=100, required=False, label="Código de barras"
    )
    cantidad = forms.IntegerField(min_value=1, max_value=2147483647)

    def clean(self):
        data = super().clean()
        code = data.get("codigo_barras")
        product = data.get("producto")
        if code:
            item = Producto.objects.filter(codigo_barras=code).first()
            if not item or (product and product.pk != item.pk):
                raise forms.ValidationError(
                    "Código desconocido o distinto al del producto seleccionado."
                )
            data["producto"] = item
        elif not product:
            raise forms.ValidationError("Selecciona un producto o introduce su código.")
        return data
