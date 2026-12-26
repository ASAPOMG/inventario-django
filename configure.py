"""Genera una clave local por instalación y conserva las existentes."""

import os
import secrets
from pathlib import Path

folder = Path(__file__).resolve().parent / ".local"
folder.mkdir(mode=0o700, exist_ok=True)
try:
    fd = os.open(folder / "django.key", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
except FileExistsError:
    print("Se conserva la clave de esta instalación.")
else:
    with os.fdopen(fd, "w") as file:
        file.write(secrets.token_urlsafe(64))
    print("Clave generada. Ejecuta python manage.py migrate.")
