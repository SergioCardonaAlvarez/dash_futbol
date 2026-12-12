"""Dashboard GPS: área no competitiva (preparación física). Fuente 2: SQLite."""
from datetime import datetime

import dash
import dash_ag_grid as dag
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, State, callback, dcc, html

from utils.data_loader import DataError, cargar_gps
from utils.pdf_export import generar_informe

dash.register_page(__name__, path="/gps", name="GPS", title="GPS")

PLANTILLA = "plotly_white"
ORDEN_SESIONES = ["MD-4", "MD-3", "MD-2", "MD-1", "MD"]
COLORES_SESION = {"MD-4": "#9ecae1", "MD-3": "#4292c6", "MD-2": "#fdae6b",
                  "MD-1": "#bdbdbd", "MD": "#d62728"}

# Métricas disponibles: columna -> etiqueta
METRICAS = {
    "distancia_total": "Distancia total (m)",
    "hsr": "HSR (m)",
    "distancia_sprint": "Distancia sprint (m)",
    "n_sprints": "Nº sprints",
    "aceleraciones": "Aceleraciones",
    "deceleraciones": "Deceleraciones",
    "vel_max": "Velocidad máx. (km/h)",
    "player_load": "Player Load",
}


# ---------------------------------------------------------------------------
# Datos
# ---------------------------------------------------------------------------
def filtrar_gps(fecha_inicio, fecha_fin, sesiones, posiciones, jugadores):
    """Las fechas se filtran en SQL (cargar_gps); el resto, en pandas."""
    df = cargar_gps(fecha_inicio[:10] if fecha_inicio else None,
                    fecha_fin[:10] if fecha_fin else None)
    if sesiones is not None:
        df = df[df["tipo_sesion"].isin(sesiones)]
    if posiciones:
        df = df[df["posicion"].isin(posiciones)]
    if jugadores:
        df = df[df["jugador"].isin(jugadores)]
    df = df.copy()
    # Microciclo = fecha del partido (domingo) al que pertenece cada sesión
    df["microciclo"] = df["fecha"] + pd.to_timedelta((6 - df["fecha"].dt.dayofweek) % 7, unit="D")
    return df


def agregacion(metrica):
    """La velocidad máxima no se suma: se toma el máximo."""
    return "max" if metrica == "vel_max" else "sum"


def miles(x):
    """Formato español de miles: 10.250"""
    return f"{x:,.0f}".replace(",", ".")


def calcular_kpis(df):
    return {
        "Sesiones": df["fecha"].nunique(),
        "Distancia media (m)": miles(df["distancia_total"].mean()),
        "HSR medio (m)": miles(df["hsr"].mean()),
        "Vel. máx. (km/h)": f"{df['vel_max'].max():.1f}",
    }


def tabla_resumen(df):
    """Resumen por jugador para el PDF."""
    t = df.groupby("jugador").agg(
        Posición=("posicion", "first"), Sesiones=("fecha", "count"),
        Distancia=("distancia_total", "sum"), HSR=("hsr", "sum"),
        Sprint=("distancia_sprint", "sum"), Acc=("aceleraciones", "sum"),
        VelMax=("vel_max", "max"),
    ).sort_values("Distancia", ascending=False).reset_index()
    for col in ["Distancia", "HSR", "Sprint"]:
        t[col] = t[col].apply(miles)
    return t.rename(columns={"jugador": "Jugador", "VelMax": "Vel. máx."})


# ---------------------------------------------------------------------------
# Gráficos
# ---------------------------------------------------------------------------
def estilo_comun(fig):
    fig.update_layout(margin={"l": 10, "r": 10, "t": 10, "b": 10},
                      legend={"orientation": "h", "y": -0.25})
    return fig


def figura_vacia(mensaje):
    fig = go.Figure()
    fig.add_annotation(text=mensaje, showarrow=False, font={"size": 14})
    fig.update_layout(template=PLANTILLA, xaxis={"visible": False}, yaxis={"visible": False})
    return fig


def fig_microciclo(df, m):
    """Barras: media por jugador de cada sesión, apiladas por día MD."""
    d = df.groupby(["microciclo", "tipo_sesion"], as_index=False)[m].mean()
    d = d.sort_values("microciclo")
    d["Microciclo"] = "MD " + d["microciclo"].dt.strftime("%d/%m")
    fig = px.bar(
        d, x="Microciclo", y=m, color="tipo_sesion",
        barmode="group" if m == "vel_max" else "stack",
        category_orders={"tipo_sesion": ORDEN_SESIONES},
        color_discrete_map=COLORES_SESION, template=PLANTILLA,
        labels={m: METRICAS[m], "tipo_sesion": "Sesión", "Microciclo": ""},
    )
    return estilo_comun(fig)


def fig_perfil_md(df, m):
    """Box plot: distribución de la métrica según el día del microciclo."""
    fig = px.box(
        df, x="tipo_sesion", y=m, color="tipo_sesion", points="outliers",
        category_orders={"tipo_sesion": ORDEN_SESIONES},
        color_discrete_map=COLORES_SESION, template=PLANTILLA,
        hover_data=["jugador", "fecha"],
        labels={m: METRICAS[m], "tipo_sesion": ""},
    )
    fig.update_layout(showlegend=False)
    return estilo_comun(fig)


def fig_heatmap(df, m):
    """Mapa de calor: carga semanal de cada jugador en cada microciclo."""
    pivot = df.groupby(["jugador", "microciclo"])[m].agg(agregacion(m)).unstack("microciclo")
    pivot.columns = [c.strftime("%d/%m") for c in pivot.columns]
    fig = px.imshow(
        pivot, aspect="auto", color_continuous_scale="Oranges",
        text_auto=".1f" if m == "vel_max" else ".0f",
        labels={"x": "Microciclo (fecha del MD)", "y": "", "color": METRICAS[m]},
    )
    fig.update_layout(template=PLANTILLA, height=max(300, 28 * len(pivot) + 120))
    return estilo_comun(fig)


# ---------------------------------------------------------------------------
# Tabla AG Grid
# ---------------------------------------------------------------------------
COLUMNAS_TABLA = [
    {"field": "fecha", "headerName": "Fecha", "pinned": "left", "minWidth": 115},
    {"field": "jugador", "headerName": "Jugador", "pinned": "left", "minWidth": 140},
    {"field": "posicion", "headerName": "Posición"},
    {"field": "tipo_sesion", "headerName": "Sesión"},
    {"field": "duracion_min", "headerName": "Min", "type": "numericColumn"},
    {"field": "distancia_total", "headerName": "Distancia (m)", "type": "numericColumn"},
    {
        "field": "hsr", "headerName": "HSR (m)", "type": "numericColumn",
        # Resalta en naranja los valores altos de HSR
        "cellStyle": {"styleConditions": [
            {"condition": "params.value >= 700",
             "style": {"backgroundColor": "#ffd8b0", "fontWeight": "bold"}},
        ]},
    },
    {"field": "distancia_sprint", "headerName": "Sprint (m)", "type": "numericColumn"},
    {"field": "n_sprints", "headerName": "Nº sprints", "type": "numericColumn"},
    {"field": "aceleraciones", "headerName": "Acc", "type": "numericColumn"},
    {"field": "deceleraciones", "headerName": "Dec", "type": "numericColumn"},
    {"field": "vel_max", "headerName": "Vel. máx.", "type": "numericColumn"},
    {"field": "player_load", "headerName": "Player Load", "type": "numericColumn"},
]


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


def tarjeta(titulo, contenido):
    return dbc.Card(dbc.CardBody([html.H5(titulo, className="card-title"), contenido]),
                    className="h-100")


def layout(**kwargs):
    try:
        df = cargar_gps()
    except DataError as e:
        return dbc.Alert(str(e), color="danger")

    fecha_min = df["fecha"].min().date()
    fecha_max = df["fecha"].max().date()

    cabecera = dbc.Row([
        dbc.Col(html.H2("Dashboard GPS · Carga externa", className="mb-0"), md=8),
        dbc.Col(
            dbc.Button([html.I(className="bi bi-file-earmark-pdf me-2"), "Exportar PDF"],
                       id="gps-boton-pdf", color="danger"),
            md=4, className="text-md-end mt-2 mt-md-0",
        ),
    ], className="align-items-center mb-3")

    filtros = dbc.Card(
        dbc.CardBody([
            dbc.Row([
                dbc.Col([
                    dbc.Label("Rango de fechas"),
                    dcc.DatePickerRange(
                        id="gps-fechas",
                        min_date_allowed=fecha_min, max_date_allowed=fecha_max,
                        start_date=fecha_min, end_date=fecha_max,
                        display_format="DD/MM/YYYY", first_day_of_week=1,
                    ),
                ], md=4),
                dbc.Col([
                    dbc.Label("Métrica"),
                    dcc.Dropdown(id="gps-metrica",
                                 options=[{"label": v, "value": k} for k, v in METRICAS.items()],
                                 value="distancia_total", clearable=False),
                ], md=3),
                dbc.Col([
                    dbc.Label("Posición"),
                    dcc.Dropdown(id="gps-posiciones", options=sorted(df["posicion"].unique()),
                                 multi=True, placeholder="Todas"),
                ], md=2),
                dbc.Col([
                    dbc.Label("Jugadores"),
                    dcc.Dropdown(id="gps-jugadores", options=sorted(df["jugador"].unique()),
                                 multi=True, placeholder="Todos"),
                ], md=3),
            ], className="g-3"),
            dbc.Row([
                dbc.Col([
                    dbc.Label("Tipo de sesión", className="me-3"),
                    dbc.Checklist(id="gps-sesiones", options=ORDEN_SESIONES,
                                  value=ORDEN_SESIONES, inline=True),
                ]),
            ], className="mt-3"),
        ]),
        className="mb-4 filtros",
    )

    kpis = dbc.Row([
        dbc.Col(tarjeta_kpi("Sesiones", "gps-kpi-sesiones", "bi-calendar-week"), xs=6, md=3, className="mb-3"),
        dbc.Col(tarjeta_kpi("Distancia media (m)", "gps-kpi-distancia", "bi-signpost-split"), xs=6, md=3, className="mb-3"),
        dbc.Col(tarjeta_kpi("HSR medio (m)", "gps-kpi-hsr", "bi-lightning-charge"), xs=6, md=3, className="mb-3"),
        dbc.Col(tarjeta_kpi("Vel. máx. (km/h)", "gps-kpi-vmax", "bi-speedometer2"), xs=6, md=3, className="mb-3"),
    ])

    grafico = lambda id_: dcc.Loading(dcc.Graph(id=id_, config={"displaylogo": False}), type="circle")

    graficos = html.Div([
        dbc.Row([
            dbc.Col(tarjeta("Carga por microciclo (media por jugador)", grafico("gps-graf-microciclo")),
                    lg=7, className="mb-4"),
            dbc.Col(tarjeta("Perfil del microciclo", grafico("gps-graf-perfil")),
                    lg=5, className="mb-4"),
        ]),
        dbc.Row([
            dbc.Col(tarjeta("Carga semanal por jugador", grafico("gps-graf-heatmap")), className="mb-4"),
        ]),
    ])

    tabla = tarjeta(
        "Registro de sesiones",
        html.Div([
            dbc.Button([html.I(className="bi bi-filetype-csv me-2"), "Exportar CSV"],
                       id="gps-boton-csv", color="secondary", size="sm", className="mb-2"),
            dcc.Loading(dag.AgGrid(
                id="gps-tabla",
                columnDefs=COLUMNAS_TABLA,
                rowData=[],
                defaultColDef={"sortable": True, "filter": True, "floatingFilter": True,
                               "resizable": True, "minWidth": 95},
                dashGridOptions={"pagination": True, "paginationPageSize": 15,
                                 "animateRows": True},
                csvExportParams={"fileName": "sesiones_gps.csv"},
                style={"height": "560px"},
            ), type="circle"),
        ]),
    )

    return html.Div([
        cabecera,
        filtros,
        dcc.Download(id="gps-descarga"),
        dcc.Loading(html.Div(id="gps-pdf-estado"), type="dot"),
        html.Div(id="gps-alerta"),
        kpis,
        graficos,
        dbc.Row(dbc.Col(tabla, className="mb-4")),
    ])


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------
FILTROS = [
    ("gps-fechas", "start_date"), ("gps-fechas", "end_date"), ("gps-sesiones", "value"),
    ("gps-posiciones", "value"), ("gps-jugadores", "value"),
]


@callback(Output("gps-jugadores", "options"), Input("gps-posiciones", "value"))
def actualizar_lista_jugadores(posiciones):
    """Filtro encadenado posición -> jugadores."""
    try:
        df = cargar_gps()
    except DataError:
        return []
    if posiciones:
        df = df[df["posicion"].isin(posiciones)]
    return sorted(df["jugador"].unique())


@callback(
    Output("gps-kpi-sesiones", "children"),
    Output("gps-kpi-distancia", "children"),
    Output("gps-kpi-hsr", "children"),
    Output("gps-kpi-vmax", "children"),
    Output("gps-graf-microciclo", "figure"),
    Output("gps-graf-perfil", "figure"),
    Output("gps-graf-heatmap", "figure"),
    Output("gps-tabla", "rowData"),
    Output("gps-alerta", "children"),
    *[Input(c, p) for c, p in FILTROS],
    Input("gps-metrica", "value"),
)
def actualizar_dashboard(fecha_inicio, fecha_fin, sesiones, posiciones, jugadores, metrica):
    """Recalcula KPIs, gráficos y tabla cuando cambia cualquier filtro."""
    try:
        df = filtrar_gps(fecha_inicio, fecha_fin, sesiones, posiciones, jugadores)
    except DataError as e:
        vacia = figura_vacia("Error al cargar los datos")
        return "–", "–", "–", "–", vacia, vacia, vacia, [], dbc.Alert(str(e), color="danger")

    if df.empty:
        vacia = figura_vacia("Sin datos para los filtros seleccionados")
        aviso = dbc.Alert("No hay sesiones para esta combinación de filtros.", color="warning")
        return "–", "–", "–", "–", vacia, vacia, vacia, [], aviso

    k = calcular_kpis(df)

    # Datos para la tabla: fecha como texto ISO para que ordene bien
    filas = df.drop(columns="microciclo").assign(fecha=df["fecha"].dt.strftime("%Y-%m-%d"))

    return (k["Sesiones"], k["Distancia media (m)"], k["HSR medio (m)"], k["Vel. máx. (km/h)"],
            fig_microciclo(df, metrica), fig_perfil_md(df, metrica), fig_heatmap(df, metrica),
            filas.to_dict("records"), None)


@callback(Output("gps-tabla", "exportDataAsCsv"), Input("gps-boton-csv", "n_clicks"),
          prevent_initial_call=True)
def exportar_csv(n_clicks):
    """AG Grid exporta a CSV las filas visibles (respetando sus filtros)."""
    return True


@callback(
    Output("gps-descarga", "data"),
    Output("gps-pdf-estado", "children"),
    Input("gps-boton-pdf", "n_clicks"),
    *[State(c, p) for c, p in FILTROS],
    State("gps-metrica", "value"),
    prevent_initial_call=True,
)
def exportar_pdf(n_clicks, fecha_inicio, fecha_fin, sesiones, posiciones, jugadores, metrica):
    """Informe PDF con los filtros activos (misma plantilla que Performance)."""
    try:
        df = filtrar_gps(fecha_inicio, fecha_fin, sesiones, posiciones, jugadores)
    except DataError as e:
        return dash.no_update, dbc.Alert(str(e), color="danger")
    if df.empty:
        return dash.no_update, dbc.Alert("No hay datos que exportar con estos filtros.",
                                         color="warning")

    def fmt(fecha):
        return pd.to_datetime(fecha).strftime("%d/%m/%Y") if fecha else "-"

    filtros_texto = (
        f"Periodo: {fmt(fecha_inicio)} a {fmt(fecha_fin)}   |   Métrica: {METRICAS[metrica]}   |   "
        f"Sesiones: {', '.join(sesiones)}   |   "
        f"Posiciones: {', '.join(posiciones) if posiciones else 'Todas'}   |   "
        f"Jugadores: {', '.join(jugadores) if jugadores else 'Todos'}"
    )

    try:
        pdf = generar_informe(
            titulo="Informe GPS · Carga externa",
            filtros_texto=filtros_texto,
            kpis=calcular_kpis(df),
            figuras=[
                (f"Carga por microciclo: {METRICAS[metrica]}", fig_microciclo(df, metrica)),
                (f"Perfil del microciclo: {METRICAS[metrica]}", fig_perfil_md(df, metrica)),
            ],
            tabla_df=tabla_resumen(df),
            titulo_tabla="Resumen acumulado por jugador",
        )
    except Exception as e:
        return dash.no_update, dbc.Alert(f"No se pudo generar el PDF: {e}", color="danger")

    nombre = f"informe_gps_{datetime.now():%Y%m%d_%H%M}.pdf"
    return dcc.send_bytes(pdf, nombre), None