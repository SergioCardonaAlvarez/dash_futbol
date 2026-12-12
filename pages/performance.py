"""Dashboard de Performance: estadísticas de partido (fuente 1: CSV)."""
from datetime import datetime

import dash
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, State, callback, dcc, html

from utils.data_loader import DataError, cargar_performance
from utils.pdf_export import generar_informe

dash.register_page(__name__, path="/performance", name="Performance", title="Performance")

PLANTILLA = "plotly_white"
COLORES_POSICION = {"Portero": "#6c757d", "Defensa": "#0d6efd",
                    "Centrocampista": "#ff7f0e", "Delantero": "#d62728"}


# ---------------------------------------------------------------------------
# Datos
# ---------------------------------------------------------------------------
def filtrar_performance(fecha_inicio, fecha_fin, posiciones, jugadores):
    """Aplica los filtros de la página (lo usan el dashboard y el PDF)."""
    df = cargar_performance()
    if fecha_inicio:
        df = df[df["fecha"] >= pd.to_datetime(fecha_inicio)]
    if fecha_fin:
        df = df[df["fecha"] <= pd.to_datetime(fecha_fin)]
    if posiciones:
        df = df[df["posicion"].isin(posiciones)]
    if jugadores:
        df = df[df["jugador"].isin(jugadores)]
    return df


def calcular_kpis(df):
    return {
        "Partidos": df["jornada"].nunique(),
        "Goles": int(df["goles"].sum()),
        "xG": f"{df['xg'].sum():.1f}",
        "Valoración media": f"{df['valoracion'].mean():.2f}",
    }


def tabla_resumen(df):
    """Resumen por jugador para el PDF."""
    t = df.groupby("jugador").agg(
        Posición=("posicion", "first"), PJ=("jornada", "nunique"),
        Minutos=("minutos", "sum"), Goles=("goles", "sum"),
        Asist=("asistencias", "sum"), xG=("xg", "sum"), Val=("valoracion", "mean"),
    ).sort_values("Minutos", ascending=False).reset_index()
    t["xG"] = t["xG"].round(1)
    t["Val"] = t["Val"].round(2)
    return t.rename(columns={"jugador": "Jugador"})


# ---------------------------------------------------------------------------
# Gráficos (los mismos para la web y para el PDF)
# ---------------------------------------------------------------------------
def estilo_comun(fig):
    fig.update_layout(margin={"l": 10, "r": 10, "t": 10, "b": 10},
                      legend={"orientation": "h", "y": -0.2})
    return fig


def figura_vacia(mensaje):
    fig = go.Figure()
    fig.add_annotation(text=mensaje, showarrow=False, font={"size": 14})
    fig.update_layout(template=PLANTILLA, xaxis={"visible": False}, yaxis={"visible": False})
    return fig


def fig_evolucion(df):
    """Líneas: goles vs xG por jornada."""
    d = df.groupby(["jornada", "rival"], as_index=False)[["goles", "xg"]].sum()
    d = d.melt(id_vars=["jornada", "rival"], value_vars=["goles", "xg"],
               var_name="Métrica", value_name="Valor")
    fig = px.line(d, x="jornada", y="Valor", color="Métrica", markers=True,
                  hover_data={"rival": True}, template=PLANTILLA,
                  labels={"jornada": "Jornada"})
    return estilo_comun(fig)


def fig_ranking(df):
    """Barras horizontales: top 10 en goles + asistencias."""
    d = df.groupby("jugador", as_index=False)[["goles", "asistencias"]].sum()
    d["total"] = d["goles"] + d["asistencias"]
    d = d.sort_values("total").tail(10)
    fig = px.bar(d, y="jugador", x=["goles", "asistencias"], orientation="h",
                 template=PLANTILLA,
                 labels={"value": "Total", "jugador": "", "variable": ""})
    return estilo_comun(fig)


def fig_scatter(df):
    """Dispersión: precisión de pase vs valoración (tamaño = minutos)."""
    d = df.groupby(["jugador", "posicion"], as_index=False).agg(
        precision=("precision_pases", "mean"),
        valoracion=("valoracion", "mean"),
        minutos=("minutos", "sum"),
    )
    fig = px.scatter(d, x="precision", y="valoracion", size="minutos", color="posicion",
                     hover_name="jugador", color_discrete_map=COLORES_POSICION,
                     template=PLANTILLA,
                     labels={"precision": "Precisión de pase media (%)",
                             "valoracion": "Valoración media", "posicion": "Posición"})
    return estilo_comun(fig)


# ---------------------------------------------------------------------------
# Componentes de la interfaz
# ---------------------------------------------------------------------------
def tarjeta_kpi(titulo, id_valor, icono):
    return dbc.Card(
        dbc.CardBody([
            html.Div([html.I(className=f"bi {icono} me-2"), titulo], className="kpi-titulo"),
            html.H3("–", id=id_valor, className="kpi-valor mb-0"),
        ]),
        className="kpi-card h-100",
    )


def tarjeta_grafico(titulo, id_grafico):
    return dbc.Card(
        dbc.CardBody([
            html.H5(titulo, className="card-title"),
            dcc.Loading(dcc.Graph(id=id_grafico, config={"displaylogo": False}), type="circle"),
        ]),
        className="h-100",
    )


def layout(**kwargs):
    try:
        df = cargar_performance()
    except DataError as e:
        return dbc.Alert(str(e), color="danger")

    fecha_min = df["fecha"].min().date()
    fecha_max = df["fecha"].max().date()

    cabecera = dbc.Row([
        dbc.Col(html.H2("Dashboard de Performance", className="mb-0"), md=8),
        dbc.Col(
            dbc.Button([html.I(className="bi bi-file-earmark-pdf me-2"), "Exportar PDF"],
                       id="perf-boton-pdf", color="danger"),
            md=4, className="text-md-end mt-2 mt-md-0",
        ),
    ], className="align-items-center mb-3")

    filtros = dbc.Card(
        dbc.CardBody(
            dbc.Row([
                dbc.Col([
                    dbc.Label("Rango de fechas"),
                    dcc.DatePickerRange(
                        id="perf-fechas",
                        min_date_allowed=fecha_min, max_date_allowed=fecha_max,
                        start_date=fecha_min, end_date=fecha_max,
                        display_format="DD/MM/YYYY", first_day_of_week=1,
                    ),
                ], md=4),
                dbc.Col([
                    dbc.Label("Posición"),
                    dcc.Dropdown(id="perf-posiciones", options=sorted(df["posicion"].unique()),
                                 multi=True, placeholder="Todas"),
                ], md=3),
                dbc.Col([
                    dbc.Label("Jugadores"),
                    dcc.Dropdown(id="perf-jugadores", options=sorted(df["jugador"].unique()),
                                 multi=True, placeholder="Todos"),
                ], md=5),
            ], className="g-3")
        ),
        className="mb-4 filtros",
    )

    kpis = dbc.Row([
        dbc.Col(tarjeta_kpi("Partidos", "perf-kpi-partidos", "bi-calendar-event"), xs=6, md=3, className="mb-3"),
        dbc.Col(tarjeta_kpi("Goles", "perf-kpi-goles", "bi-bullseye"), xs=6, md=3, className="mb-3"),
        dbc.Col(tarjeta_kpi("xG", "perf-kpi-xg", "bi-graph-up"), xs=6, md=3, className="mb-3"),
        dbc.Col(tarjeta_kpi("Valoración media", "perf-kpi-valoracion", "bi-star"), xs=6, md=3, className="mb-3"),
    ])

    graficos = html.Div([
        dbc.Row([
            dbc.Col(tarjeta_grafico("Goles vs xG por jornada", "perf-graf-evolucion"), lg=7, className="mb-4"),
            dbc.Col(tarjeta_grafico("Top 10: goles + asistencias", "perf-graf-ranking"), lg=5, className="mb-4"),
        ]),
        dbc.Row([
            dbc.Col(tarjeta_grafico("Precisión de pase vs valoración (tamaño = minutos)", "perf-graf-scatter"),
                    className="mb-4"),
        ]),
    ])

    return html.Div([
        cabecera,
        filtros,
        dcc.Download(id="perf-descarga"),
        dcc.Loading(html.Div(id="perf-pdf-estado"), type="dot"),
        html.Div(id="perf-alerta"),
        kpis,
        graficos,
    ])


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------
@callback(Output("perf-jugadores", "options"), Input("perf-posiciones", "value"))
def actualizar_lista_jugadores(posiciones):
    """Filtro encadenado: solo muestra jugadores de las posiciones elegidas."""
    try:
        df = cargar_performance()
    except DataError:
        return []
    if posiciones:
        df = df[df["posicion"].isin(posiciones)]
    return sorted(df["jugador"].unique())


@callback(
    Output("perf-kpi-partidos", "children"),
    Output("perf-kpi-goles", "children"),
    Output("perf-kpi-xg", "children"),
    Output("perf-kpi-valoracion", "children"),
    Output("perf-graf-evolucion", "figure"),
    Output("perf-graf-ranking", "figure"),
    Output("perf-graf-scatter", "figure"),
    Output("perf-alerta", "children"),
    Input("perf-fechas", "start_date"),
    Input("perf-fechas", "end_date"),
    Input("perf-posiciones", "value"),
    Input("perf-jugadores", "value"),
)
def actualizar_dashboard(fecha_inicio, fecha_fin, posiciones, jugadores):
    """Recalcula KPIs y gráficos cada vez que cambia un filtro."""
    try:
        df = filtrar_performance(fecha_inicio, fecha_fin, posiciones, jugadores)
    except DataError as e:
        vacia = figura_vacia("Error al cargar los datos")
        return "–", "–", "–", "–", vacia, vacia, vacia, dbc.Alert(str(e), color="danger")

    if df.empty:
        vacia = figura_vacia("Sin datos para los filtros seleccionados")
        aviso = dbc.Alert("No hay datos para esta combinación de filtros.", color="warning")
        return "–", "–", "–", "–", vacia, vacia, vacia, aviso

    k = calcular_kpis(df)
    return (k["Partidos"], k["Goles"], k["xG"], k["Valoración media"],
            fig_evolucion(df), fig_ranking(df), fig_scatter(df), None)


@callback(
    Output("perf-descarga", "data"),
    Output("perf-pdf-estado", "children"),
    Input("perf-boton-pdf", "n_clicks"),
    State("perf-fechas", "start_date"),
    State("perf-fechas", "end_date"),
    State("perf-posiciones", "value"),
    State("perf-jugadores", "value"),
    prevent_initial_call=True,
)
def exportar_pdf(n_clicks, fecha_inicio, fecha_fin, posiciones, jugadores):
    """Genera el informe PDF con los filtros activos y lo descarga."""
    try:
        df = filtrar_performance(fecha_inicio, fecha_fin, posiciones, jugadores)
    except DataError as e:
        return dash.no_update, dbc.Alert(str(e), color="danger")

    if df.empty:
        return dash.no_update, dbc.Alert("No hay datos que exportar con estos filtros.",
                                         color="warning")

    def fmt(fecha):
        return pd.to_datetime(fecha).strftime("%d/%m/%Y") if fecha else "-"

    filtros_texto = (
        f"Periodo: {fmt(fecha_inicio)} a {fmt(fecha_fin)}   |   "
        f"Posiciones: {', '.join(posiciones) if posiciones else 'Todas'}   |   "
        f"Jugadores: {', '.join(jugadores) if jugadores else 'Todos'}"
    )

    try:
        pdf = generar_informe(
            titulo="Informe de Performance",
            filtros_texto=filtros_texto,
            kpis=calcular_kpis(df),
            figuras=[
                ("Goles vs xG por jornada", fig_evolucion(df)),
                ("Top 10: goles + asistencias", fig_ranking(df)),
            ],
            tabla_df=tabla_resumen(df),
            titulo_tabla="Resumen por jugador",
        )
    except Exception as e:
        return dash.no_update, dbc.Alert(f"No se pudo generar el PDF: {e}", color="danger")

    nombre = f"informe_performance_{datetime.now():%Y%m%d_%H%M}.pdf"
    return dcc.send_bytes(pdf, nombre), None