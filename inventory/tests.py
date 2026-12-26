import secrets
from io import StringIO
from uuid import uuid4

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client, TestCase
from django.urls import reverse

from .models import Categoria, Producto, Proveedor, Transaccion


class Instalacion(TestCase):
    def test_vacia(self):
        call_command("check_empty", stdout=StringIO())
        self.assertEqual(User.objects.count(), 0)
        self.assertEqual(Group.objects.count(), 2)
        User.objects.create_user("operador")
        with self.assertRaises(CommandError):
            call_command("check_empty", stdout=StringIO())
        self.assertTrue(User.objects.exists())

    def test_acceso_y_csrf(self):
        c = Client(enforce_csrf_checks=True)
        self.assertRedirects(c.get("/"), "/entrar/?next=/")
        self.assertEqual(c.post("/entrar/", {}).status_code, 403)
        pwd = secrets.token_urlsafe(28)
        user = User.objects.create_superuser("admin", password=pwd)
        r = c.post(
            "/entrar/",
            dict(
                username=user.username,
                password=pwd,
                csrfmiddlewaretoken=c.cookies["csrftoken"].value,
            ),
        )
        self.assertRedirects(r, "/")
        self.assertContains(c.get("/"), "Crear primera categoría")
        self.assertEqual(
            c.post("/categorias/nuevo/", {"nombre": "Prueba"}).status_code, 403
        )
        self.assertFalse(Categoria.objects.exists())


class Operaciones(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("operador")
        self.user.groups.add(Group.objects.get(name="Gerente"))
        self.client.force_login(self.user)
        self.cat = Categoria.objects.create(nombre="Prueba")
        self.p = Producto.objects.create(
            nombre="Unidad",
            precio="12.50",
            stock_minimo=4,
            cantidad=4,
            categoria=self.cat,
            codigo_barras="0123",
        )
        self.data = dict(
            operacion=str(uuid4()), tipo="venta", cantidad="1", codigo_barras="0123"
        )
        self.url = reverse("movimiento")

    def test_venta_unica(self):
        for _ in range(2):
            self.assertRedirects(
                self.client.post(self.url, self.data), reverse("historial")
            )
        self.p.refresh_from_db()
        self.assertEqual(self.p.cantidad, 3)
        self.assertEqual(Transaccion.objects.count(), 1)
        self.assertContains(self.client.get("/"), "Reponer")
        self.assertEqual(Transaccion.objects.get().operador, self.user)

    def test_referencia_reutilizada(self):
        self.client.post(self.url, self.data)
        self.assertContains(
            self.client.post(self.url, dict(self.data, tipo="compra")),
            "referencia ya se utilizó",
        )
        self.assertEqual(Transaccion.objects.count(), 1)

    def test_compra(self):
        self.client.post(
            self.url,
            dict(
                self.data,
                tipo="compra",
                producto=self.p.pk,
                codigo_barras="",
                cantidad=3,
            ),
        )
        self.p.refresh_from_db()
        self.assertEqual(self.p.cantidad, 7)
        self.assertEqual(str(Transaccion.objects.get().importe), "37.50")

    def test_venta_rechazada_sin_efectos(self):
        self.assertContains(
            self.client.post(self.url, dict(self.data, cantidad=5)),
            "existencias suficientes",
        )
        self.p.refresh_from_db()
        self.assertEqual(self.p.cantidad, 4)
        self.assertFalse(Transaccion.objects.exists())

    def test_validacion(self):
        for fields in [
            dict(cantidad=0),
            dict(cantidad=-2),
            dict(tipo="otro"),
            dict(codigo_barras="000"),
            dict(producto=self.p.pk, codigo_barras="000"),
            dict(codigo_barras=""),
        ]:
            self.assertTrue(
                self.client.post(self.url, dict(self.data, **fields))
                .context["form"]
                .errors
            )
        self.assertFalse(Transaccion.objects.exists())

    def test_editar_no_reescribe_stock_ni_precios_historicos(self):
        self.client.post(self.url, self.data)
        url = reverse("editar", args=["productos", self.p.pk])
        self.client.post(
            url,
            dict(
                nombre=self.p.nombre,
                categoria=self.cat.pk,
                precio="13",
                cantidad=999,
                stock_minimo=2,
            ),
        )
        self.p.refresh_from_db()
        self.assertEqual(self.p.cantidad, 3)
        self.assertEqual(self.p.precio, 13)
        self.assertEqual(str(Transaccion.objects.get().importe), "12.50")

    def test_permisos(self):
        self.user.groups.clear()
        self.assertEqual(self.client.get("/").status_code, 403)
        self.user.groups.add(Group.objects.get(name="Empleados"))
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.post("/productos/nuevo/", {}).status_code, 403)
        self.assertEqual(
            self.client.post(
                reverse("eliminar", args=["productos", self.p.pk])
            ).status_code,
            403,
        )
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_historia_protegida(self):
        self.client.post(self.url, self.data)
        for tipo, obj in [("productos", self.p), ("categorias", self.cat)]:
            url = reverse("eliminar", args=[tipo, obj.pk])
            self.assertEqual(self.client.get(url).status_code, 405)
            self.client.post(url)
            self.assertTrue(type(obj).objects.filter(pk=obj.pk).exists())
        self.assertTrue(Transaccion.objects.exists())

    def test_reportes_y_filtros(self):
        self.client.post(self.url, self.data)
        self.assertNotContains(self.client.get("/?q=otro"), "Unidad")
        self.assertContains(self.client.get("/movimientos/?tipo=venta"), "Unidad")
        self.assertNotContains(self.client.get("/movimientos/?tipo=compra"), "Unidad")
        for name in ("pdf", "pdf_historial"):
            response = self.client.get(reverse(name))
            self.assertTrue(response.content.startswith(b"%PDF-"))

    def test_catalogos(self):
        self.client.post(
            "/proveedores/nuevo/",
            dict(
                nombre="Proveedor",
                email="test@example.invalid",
                direccion="Prueba",
                telefono="1234",
            ),
        )
        self.assertEqual(Proveedor.objects.count(), 1)
        self.client.post(
            "/productos/nuevo/",
            dict(
                nombre="Pieza",
                cantidad=0,
                stock_minimo=1,
                categoria=self.cat.pk,
                precio="15",
            ),
        )
        self.assertTrue(Producto.objects.filter(nombre="Pieza").exists())
        for url in [
            "/proveedores/",
            "/categorias/",
            "/productos/nuevo/",
            reverse("detalle", args=[self.p.pk]),
        ]:
            self.assertEqual(self.client.get(url).status_code, 200)
