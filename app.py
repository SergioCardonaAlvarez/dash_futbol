"""
Punto de entrada de la aplicación.
Ejecutar con:  python app.py
"""
import dash
import dash_bootstrap_components as dbc
from dash import Dash, Input, Output, dcc, html
from flask import Flask, redirect, request
from flask_login import LoginManager, current_user, logout_user

import config
from auth import cargar_usuario
from components.navbar import crear_navbar
from utils.cache import cache

# ---------------------------------------------------------------------------
# 1) Servidor Flask + Flask-Login + caché
# ---------------------------------------------------------------------------
server = Flask(__name__)
server.config["SECRET_KEY"] = config.SECRET_KEY

login_manager = LoginManager()
login_manager.init_app(server)
login_manager.user_loader(cargar_usuario)

cache.init_app(server, config=config.CACHE_CONFIG)

# Rutas accesibles sin iniciar sesión (login y recursos internos de Dash)
RUTAS_PUBLICAS = ("/login", "/_dash", "/assets", "/_favicon", "/_reload-hash")


@server.before_request
def proteger_rutas():
    """Se ejecuta antes de cada petición: sin sesión, todo redirige al login."""
    if request.path.startswith(RUTAS_PUBLICAS):
        # Si ya está logueado y va al login, lo mandamos a Home
        if request.path == "/login" and current_user.is_authenticated:
            return redirect("/")
        return None
    if not current_user.is_authenticated:
        return redirect("/login")
    return None


@server.route("/logout")
def logout():
    """Cierra la sesión y vuelve al login."""
    logout_user()
    return redirect("/login")


# ---------------------------------------------------------------------------
# 2) Aplicación Dash (multipágina con Dash Pages)
# ---------------------------------------------------------------------------
app = Dash(
    __name__,
    server=server,
    use_pages=True,  # carga automáticamente los archivos de /pages
    external_stylesheets=[dbc.themes.BOOTSTRAP, dbc.icons.BOOTSTRAP],
    suppress_callback_exceptions=True,
    title="Football Data Hub",
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
)

app.layout = html.Div(
    [
        dcc.Location(id="url"),
        html.Div(id="navbar-container"),
        dbc.Container(dash.page_container, fluid="lg", className="contenido"),
    ]
)


@app.callback(Output("navbar-container", "children"), Input("url", "pathname"))
def mostrar_navbar(pathname):
    """El menú se muestra en todas las páginas excepto en el login."""
    return None if pathname == "/login" else crear_navbar()


if __name__ == "__main__":
    # Local: http://127.0.0.1:8050
    # Para probar en el móvil (misma Wi-Fi): app.run(debug=True, host="0.0.0.0")
    app.run(debug=True)