"""Tests: sin assets de Vite y con contraseñas rápidas."""

from .base import *  # noqa: F403

DEBUG = False
VITE_SKIP_MANIFEST_CHECK = True
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
# Los tests no dependen del PostGIS local: los que lo necesitan simulan la consulta.
POSTGIS = None
# Los tests nunca llaman a DeepSeek: los que prueban el chat definen una clave falsa y simulan el cliente.
DEEPSEEK_API_KEY = ""
