from django.contrib.auth.models import Group
from django.db.models.signals import post_migrate
from django.dispatch import receiver


@receiver(post_migrate)
def create_user_groups(sender, using, **kwargs):
    if sender.name == "inventory":
        for role in ("Gerente", "Empleados"):
            Group.objects.using(using).get_or_create(name=role)
