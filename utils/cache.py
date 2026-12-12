"""Objeto de caché compartido. Se conecta al servidor en app.py con cache.init_app()."""
from flask_caching import Cache

cache = Cache()