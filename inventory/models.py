from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Proveedor(models.Model):
    nombre = models.CharField(max_length=100)
    direccion = models.CharField(max_length=255)
    telefono = models.CharField(max_length=20)
    email = models.EmailField()

    def __str__(self):
        return self.nombre


class Categoria(models.Model):
    nombre = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    nombre = models.CharField(max_length=100)
    cantidad = models.PositiveIntegerField()
    precio = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    stock_minimo = models.PositiveIntegerField()
    descripcion = models.TextField(blank=True)
    categoria = models.ForeignKey("Categoria", on_delete=models.PROTECT)
    codigo_barras = models.CharField(max_length=100, unique=True, null=True, blank=True)

    def __str__(self):
        return self.nombre

    class Meta:
        ordering = ["nombre", "pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(precio__gt=0), name="precio_positivo"
            )
        ]


class Transaccion(models.Model):
    TIPO_TRANSACCION = [
        ("venta", "Venta"),
        ("compra", "Compra"),
    ]

    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    tipo = models.CharField(max_length=10, choices=TIPO_TRANSACCION)
    cantidad = models.PositiveIntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    operacion = models.UUIDField(unique=True, editable=False)
    operador = models.ForeignKey("auth.User", on_delete=models.PROTECT)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha", "-pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cantidad__gt=0), name="unidades_positivas"
            )
        ]

    @property
    def importe(self):
        return self.precio_unitario * self.cantidad

    def __str__(self):
        return f"{self.tipo} - {self.producto.nombre} - {self.cantidad}"
