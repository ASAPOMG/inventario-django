from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path, re_path

from inventory import views

base = r"^(?P<tipo>productos|categorias|proveedores)/"
urlpatterns = [
    path("admin/", admin.site.urls),
    path("entrar/", auth.LoginView.as_view(), name="login"),
    path("salir/", auth.LogoutView.as_view(), name="logout"),
    path("", views.index, name="index"),
    path("movimientos/", views.historial_transacciones, name="historial"),
    path("movimientos/nuevo/", views.registrar_transaccion, name="movimiento"),
    path("productos/<int:pk>/", views.detalle, name="detalle"),
    path("inventario.pdf", views.reporte, name="pdf"),
    path("movimientos.pdf", views.reporte, {"historial": True}, name="pdf_historial"),
    re_path(base + "$", views.catalogo, name="catalogo"),
    re_path(base + "nuevo/$", views.editar, name="nuevo"),
    re_path(base + r"(?P<pk>[0-9]+)/editar/$", views.editar, name="editar"),
    re_path(base + r"(?P<pk>[0-9]+)/eliminar/$", views.eliminar, name="eliminar"),
]
