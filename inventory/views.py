from functools import wraps
from uuid import uuid4

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F, Q
from django.db.models.deletion import ProtectedError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from .forms import CategoriaForm, ProductoForm, ProveedorForm, TransaccionForm
from .models import Categoria, Producto, Proveedor, Transaccion
from .services import registrar


def acceso(func):
    @login_required
    @wraps(func)
    def wrapper(request, *args, **kwargs):
        roles = set(request.user.groups.values_list("name", flat=True))
        request.gerente = request.user.is_superuser or "Gerente" in roles
        if not request.gerente and "Empleados" not in roles:
            raise PermissionDenied
        return func(request, *args, **kwargs)

    return wrapper


def gerencia(request):
    if not request.gerente:
        raise PermissionDenied


def productos(request):
    q = request.GET.get("q", "").strip()
    datos = Producto.objects.select_related("categoria")
    if q:
        datos = datos.filter(Q(nombre__icontains=q) | Q(codigo_barras__icontains=q))
    if request.GET.get("minimo") == "1":
        datos = datos.filter(cantidad__lt=F("stock_minimo"))
    return datos


def movimientos(request):
    datos = Transaccion.objects.select_related("producto", "operador")
    q = request.GET.get("q", "").strip()
    if q:
        datos = datos.filter(producto__nombre__icontains=q)
    if request.GET.get("tipo") in ("venta", "compra"):
        datos = datos.filter(tipo=request.GET["tipo"])
    return datos


@acceso
def index(request):
    datos = productos(request)
    total_valor = sum(p.cantidad * p.precio for p in datos)
    return render(
        request,
        "index.html",
        {
            "page_obj": Paginator(datos, 12).get_page(request.GET.get("page")),
            "valor": total_valor,
            "bajos": datos.filter(cantidad__lt=F("stock_minimo")).count(),
            "categorias": Categoria.objects.exists(),
        },
    )


@acceso
def historial_transacciones(request):
    return render(
        request,
        "historial.html",
        {
            "page_obj": Paginator(movimientos(request), 15).get_page(
                request.GET.get("page")
            )
        },
    )


@acceso
def registrar_transaccion(request):
    form = TransaccionForm(
        request.POST if request.method == "POST" else None,
        initial={"operacion": uuid4()},
    )
    if request.method == "POST" and form.is_valid():
        try:
            nuevo = registrar(**form.cleaned_data, operador=request.user)
        except ValidationError as exc:
            form.add_error(None, exc)
        except Producto.DoesNotExist:
            form.add_error(None, "El producto ya no existe.")
        else:
            messages.success(
                request,
                "Movimiento registrado."
                if nuevo
                else "Este movimiento ya estaba registrado.",
            )
            return redirect("historial")
    return render(
        request,
        "form.html",
        {"form": form, "titulo": "Nuevo movimiento", "es_movimiento": True},
    )


CATALOGOS = {
    "productos": (ProductoForm, Producto, "producto"),
    "categorias": (CategoriaForm, Categoria, "categoría"),
    "proveedores": (ProveedorForm, Proveedor, "proveedor"),
}


@acceso
def catalogo(request, tipo):
    if tipo == "productos":
        return redirect("index")
    _, model, _ = CATALOGOS[tipo]
    return render(
        request,
        "catalogo.html",
        {"tipo": tipo, "datos": model.objects.order_by("nombre")},
    )


@acceso
def detalle(request, pk):
    return render(request, "detalle.html", {"p": get_object_or_404(Producto, pk=pk)})


@acceso
@transaction.atomic
def editar(request, tipo, pk=None):
    gerencia(request)
    cls, model, label = CATALOGOS[tipo]
    obj = get_object_or_404(model.objects.select_for_update(), pk=pk) if pk else None
    form = cls(request.POST if request.method == "POST" else None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Registro guardado.")
        return redirect("catalogo", tipo=tipo)
    return render(
        request,
        "form.html",
        {"form": form, "titulo": ("Editar " if pk else "Agregar ") + label},
    )


@acceso
@require_POST
def eliminar(request, tipo, pk):
    gerencia(request)
    obj = get_object_or_404(CATALOGOS[tipo][1], pk=pk)
    try:
        obj.delete()
    except ProtectedError:
        messages.error(
            request, "Este registro tiene datos asociados y debe conservarse."
        )
    else:
        messages.success(request, "Registro eliminado.")
    return redirect("catalogo", tipo=tipo)


@acceso
def reporte(request, historial=False):
    datos = movimientos(request) if historial else productos(request)
    title = "Movimientos" if historial else "Inventario"
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{title}.pdf"'
    pdf = canvas.Canvas(response, pagesize=A4)
    pdf.setTitle(title)

    def encabezado():
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(40, 790, title)
        pdf.setFont("Helvetica", 10)
        pdf.drawString(40, 765, "Fecha / operación" if historial else "Categoría")
        pdf.drawString(200, 765, "Producto")
        pdf.drawRightString(435, 765, "Cantidad")
        pdf.drawRightString(555, 765, "Importe" if historial else "Valor")
        return 742

    y = encabezado()
    for row in datos:
        if y < 42:
            pdf.showPage()
            y = encabezado()
        if historial:
            first = (
                timezone.localtime(row.fecha).strftime("%d/%m/%Y")
                + " · "
                + row.get_tipo_display()
            )
            nombre, valor = row.producto.nombre, row.importe
        else:
            first, nombre, valor = (
                row.categoria.nombre,
                row.nombre,
                row.precio * row.cantidad,
            )
        for x, content in [(40, first), (200, nombre)]:
            while pdf.stringWidth(content, "Helvetica", 10) > 145:
                content = content[:-1]
            pdf.drawString(x, y, content)
        pdf.drawRightString(435, y, str(row.cantidad))
        pdf.drawRightString(555, y, f"${valor:,.2f}")
        y -= 18
    pdf.save()
    return response
