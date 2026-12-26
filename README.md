# Inventario · Django

**Control de existencias, compras y ventas para un comercio.** La aplicación muestra el valor de los artículos disponibles y señala cuáles hay que reponer. Cada instalación comienza sin cuentas ni datos comerciales.

[Instalación](#instalación-local) · [Primer movimiento](#primer-movimiento) · [Pruebas](#pruebas) · [Lógica de inventario](inventory/services.py)

![Panel de existencias antes de registrar el primer producto](docs/inicio.png)

## Funciones

- Catálogo de productos, categorías y proveedores. Búsqueda por nombre o código de barras.
- Valor del inventario y alertas cuando la cantidad cae por debajo del mínimo configurado. Los indicadores corresponden al filtro activo.
- Registro de compras y ventas con fecha, operador, cantidad y precio unitario del momento.
- Historial con filtros por producto y tipo de operación. Exportación a PDF de existencias y movimientos.
- Lectura manual de códigos y opción de cámara en navegadores compatibles con BarcodeDetector. La cámara requiere permiso y un contexto seguro.

## Instalación local

Usa Python 3.12 y una carpeta nueva. La instalación predeterminada usa SQLite. Si prefieres PostgreSQL, lee [la configuración opcional](#postgresql-opcional) antes de migrar.

```sh
git clone https://github.com/ASAPOMG/inventario-django.git
cd inventario-django
python3 -m venv .venv
source .venv/bin/activate
```

En PowerShell, sustituye las últimas dos líneas por `py -3.12 -m venv .venv` y `.\.venv\Scripts\Activate.ps1`. Si descargaste el ZIP, abre la terminal en la carpeta que contiene `manage.py` y omite los dos primeros comandos.

```sh
python -m pip install -r requirements.txt
python configure.py
python manage.py migrate
python manage.py check_empty
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8000
```

Entra en [la aplicación local](http://127.0.0.1:8000/) con la cuenta que acabas de crear. El correo es opcional y el envío de mensajes está deshabilitado. Para cambiar una contraseña local, ejecuta `python manage.py changepassword USUARIO` con el nombre de la cuenta.

- `configure.py` genera una clave aleatoria en `.local/django.key` y conserva la existente. La base local reside en `.local/inventario.sqlite3`. Ambos archivos son privados.
- `check_empty` se ejecuta antes de crear el primer usuario. Comprueba las migraciones, las cuentas y las cuatro tablas de negocio. Si encuentra registros, se detiene sin borrarlos. Django crea sus tablas internas, permisos y dos grupos de acceso.
- Para volver a abrir la aplicación, activa el entorno virtual y ejecuta únicamente el comando de arranque. Para detenerla, pulsa Ctrl+C.

## Primer movimiento

1. Crea una categoría y agrega un producto con 4 unidades y un mínimo de 4.
2. En **Registrar movimiento**, elige **Venta**. Selecciona el producto o introduce su código y confirma una unidad.
3. Revisa el historial y vuelve a **Productos**. Deben quedar 3 unidades con la etiqueta **Reponer**.
4. Registra una compra de una unidad. La cantidad vuelve a 4 y desaparece la alerta.

Cada movimiento corresponde a un producto. El importe utiliza el precio del catálogo al confirmar y sirve como referencia de inventario. La aplicación no calcula impuestos, costos de adquisición ni márgenes.

## Usuarios y permisos

Desde **Usuarios**, el administrador crea cuentas individuales y asigna grupos. Los usuarios ordinarios no necesitan acceso al administrador de Django.

| Perfil | Facultades |
| --- | --- |
| Empleados | Consultar existencias y proveedores, registrar compras y ventas, revisar el historial y descargar reportes. |
| Gerente | Además, mantener categorías, productos y proveedores. |
| Superusuario | Todas las operaciones anteriores y administración de cuentas y grupos. |
| Sin grupo y sin privilegios | Sin acceso al inventario. |

## Decisiones de diseño

- **Integridad.** [El servicio de movimientos](inventory/services.py) guarda la operación y el cambio de cantidad en una transacción. Si una venta dejaría existencias negativas, se revierten ambos cambios. En PostgreSQL bloquea la fila del producto. En SQLite utiliza transacciones inmediatas.
- **Reenvíos.** El formulario adjunta una referencia única. Repetir el mismo envío conserva un solo movimiento. Reutilizar la referencia con valores distintos provoca un rechazo.
- **Historial.** [Los modelos](inventory/models.py) protegen productos con movimientos y conservan el precio registrado. Tras el alta, la edición del catálogo no modifica la cantidad.
- **Interfaz.** Las plantillas de Django y los recursos locales permiten trabajar sin depender de una red de distribución de contenido.

## PostgreSQL opcional

Prepara una base **nueva y vacía** y un usuario propio con permisos para crear tablas en ella. Instala el controlador con `python -m pip install "psycopg[binary]==3.3.11"`. Antes de migrar, define en el entorno de la sesión `INVENTORY_DB=postgres`, `PGHOST`, `PGDATABASE`, `PGUSER` y `PGPASSWORD`. El puerto predeterminado es 5432 y se puede cambiar con `PGPORT`. Mantén estas variables en cada arranque. No guardes contraseñas en el repositorio.

Esta edición está diseñada para empezar desde cero. No conectes una base de otra instalación ni copies una carpeta de datos anterior sobre la nueva.

## Pruebas

```sh
python manage.py check
python manage.py test
```

La [suite](inventory/tests.py) comprueba la instalación vacía, autenticación, CSRF, roles, catálogos, ventas, compras, reenvíos, stock insuficiente, conservación del historial y generación de PDF. Usa datos ficticios en una base de prueba separada. Para probar con PostgreSQL, utiliza un entorno desechable con permisos para crear la base de prueba.

## Alcance

El servidor de desarrollo está destinado al uso local. Antes de exponer la aplicación en una red, configura un servidor de producción, HTTPS, hosts autorizados, cookies seguras, protección del acceso y respaldos con restauración probada. La zona horaria se configura con `INVENTORY_TIMEZONE` y la clave local se puede sustituir mediante `INVENTORY_SECRET_KEY`.
