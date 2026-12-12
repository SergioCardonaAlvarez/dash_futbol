"""Página de inicio de sesión."""
import dash
import dash_bootstrap_components as dbc
from dash import Input, Output, State, callback, dcc, html
from flask_login import login_user

from auth import User, validar_credenciales

dash.register_page(__name__, path="/login", title="Login")

layout = dbc.Row(
    dbc.Col(
        dbc.Card(
            dbc.CardBody(
                [
                    html.H3("Football Data Hub", className="text-center mb-1"),
                    html.P("Inicia sesión para continuar", className="text-center text-muted mb-4"),
                    dbc.Input(id="login-usuario", placeholder="Usuario", className="mb-3"),
                    dbc.Input(id="login-password", placeholder="Contraseña",
                              type="password", className="mb-3"),
                    dbc.Button("Entrar", id="login-boton", color="dark", className="w-100"),
                    html.Div(id="login-mensaje", className="mt-3"),
                ]
            ),
            className="shadow",
        ),
        xs=12, sm=8, md=5, lg=4,
    ),
    justify="center",
    className="pagina-login",
)


@callback(
    Output("login-mensaje", "children"),
    Input("login-boton", "n_clicks"),
    Input("login-password", "n_submit"),  # permite entrar pulsando Enter
    State("login-usuario", "value"),
    State("login-password", "value"),
    prevent_initial_call=True,
)
def hacer_login(n_clicks, n_submit, usuario, password):
    """Valida las credenciales; si son correctas, crea la sesión y va a Home."""
    if validar_credenciales(usuario, password):
        login_user(User(usuario))
        return dcc.Location(href="/", id="redir-home", refresh=True)
    return dbc.Alert("Usuario o contraseña incorrectos", color="danger")