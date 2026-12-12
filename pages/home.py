"""Página de bienvenida."""
import dash
import dash_bootstrap_components as dbc
from dash import html
from flask_login import current_user

dash.register_page(__name__, path="/", name="Home", title="Home")


def tarjeta_acceso(icono, titulo, texto, enlace):
    """Tarjeta de acceso rápido a un dashboard."""
    return dbc.Card(
        dbc.CardBody([
            html.I(className=f"bi {icono}"),
            html.H4(titulo, className="mt-2"),
            html.P(texto, className="text-muted"),
            dbc.Button("Ir al dashboard", href=enlace, color="dark"),
        ]),
        className="home-card h-100",
    )


def layout(**kwargs):
    usuario = current_user.id if current_user.is_authenticated else ""
    return html.Div([
        html.Div([
            html.H1(f"Bienvenido, {usuario}"),
            html.P("Football Data Hub centraliza los datos de rendimiento competitivo "
                   "y de carga física del equipo en un único sitio.", className="lead mb-0"),
        ], className="hero"),
        dbc.Row([
            dbc.Col(tarjeta_acceso(
                "bi-trophy", "Performance",
                "Estadísticas de partido por jugador y jornada: goles, xG, pases y valoración. "
                "Exportable a PDF.", "/performance"), md=6, className="mb-4"),
            dbc.Col(tarjeta_acceso(
                "bi-geo-alt", "GPS · Carga externa",
                "Distancia, HSR, sprints y aceleraciones por sesión y microciclo. "
                "Tabla interactiva y exportación a PDF/CSV.", "/gps"), md=6, className="mb-4"),
        ]),
    ])