"""Barra de navegación común a todas las páginas."""
import dash_bootstrap_components as dbc
from dash import html


def crear_navbar():
    """NavbarSimple se pliega sola en móvil (botón hamburguesa)."""
    return dbc.NavbarSimple(
        brand=html.Span([html.I(className="bi bi-activity me-2"), "Football Data Hub"]),
        brand_href="/",
        color="dark",
        dark=True,
        className="navbar-principal mb-4",
        children=[
            dbc.NavItem(dbc.NavLink("Home", href="/", active="exact")),
            dbc.NavItem(dbc.NavLink("Performance", href="/performance", active="exact")),
            dbc.NavItem(dbc.NavLink("GPS", href="/gps", active="exact")),
            dbc.NavItem(
                dbc.NavLink(
                    [html.I(className="bi bi-box-arrow-right me-1"), "Cerrar sesión"],
                    href="/logout",
                    external_link=True,  # recarga completa: pasa por Flask
                )
            ),
        ],
    )