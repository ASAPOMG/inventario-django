"""Cada envío registra como máximo una operación de inventario."""

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Producto, Transaccion


@transaction.atomic
def registrar(*, producto, tipo, cantidad, operacion, operador, codigo_barras=""):
    if tipo not in {"compra", "venta"} or cantidad <= 0:
        raise ValidationError("Movimiento incorrecto.")
    item = Producto.objects.select_for_update().get(pk=producto.pk)
    if codigo_barras and item.codigo_barras != codigo_barras:
        raise ValidationError("El código cambió. Verifica el producto.")
    movimiento, nuevo = Transaccion.objects.get_or_create(
        operacion=operacion,
        defaults=dict(
            producto=item,
            tipo=tipo,
            cantidad=cantidad,
            precio_unitario=item.precio,
            operador=operador,
        ),
    )
    if not nuevo:
        if (
            movimiento.producto_id,
            movimiento.operador_id,
            movimiento.cantidad,
            movimiento.tipo,
        ) != (item.pk, operador.pk, cantidad, tipo):
            raise ValidationError(
                "La referencia ya se utilizó. Abre un movimiento nuevo."
            )
        return False
    item.cantidad += cantidad if tipo == "compra" else -cantidad
    if item.cantidad < 0:
        raise ValidationError("No hay existencias suficientes para la venta.")
    if item.cantidad > 2147483647:
        raise ValidationError("La cantidad resultante excede el límite.")
    item.save(update_fields=["cantidad"])
    return True
