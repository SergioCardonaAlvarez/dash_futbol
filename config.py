"""Configuración central de la aplicación."""
import os
from pathlib import Path

# Carpeta raíz del proyecto y carpeta de datos
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

# Fuentes de datos
PERFORMANCE_CSV = DATA_DIR / "performance.csv"   # fuente 1: CSV
GPS_DB = DATA_DIR / "gps.db"                     # fuente 2: SQLite

# Clave para firmar las cookies de sesión de Flask-Login
SECRET_KEY = os.environ.get("SECRET_KEY", "cambia-esta-clave-en-produccion")

# Credenciales pedidas en el enunciado
USUARIO_ADMIN = "admin"
PASSWORD_ADMIN = "admin"

# Caché: en memoria, los datos se guardan 10 minutos
CACHE_CONFIG = {
    "CACHE_TYPE": "SimpleCache",
    "CACHE_DEFAULT_TIMEOUT": 600,
}