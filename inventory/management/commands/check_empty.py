from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from inventory.models import Categoria, Producto, Proveedor, Transaccion


class Command(BaseCommand):
    help = "Verifica la instalación antes de crear la primera cuenta."

    def handle(self, *args, **kwargs):
        executor = MigrationExecutor(connection)
        if executor.migration_plan(executor.loader.graph.leaf_nodes()):
            raise CommandError("Hay migraciones pendientes.")
        for model in (get_user_model(), Categoria, Proveedor, Producto, Transaccion):
            if model.objects.exists():
                raise CommandError(
                    "Instalación ya utilizada. Se conservan todos los datos."
                )
        self.stdout.write("Instalación vacía. Puedes crear tu primer administrador.")
