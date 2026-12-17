"""
Alternativa ligera a kaleido para los gráficos de los informes PDF.

kaleido necesita abrir Chrome, que no está instalado en el servidor donde se
publica la app y consume demasiada memoria para un plan gratuito. Este módulo
redibuja con matplotlib los tipos de gráfico que usan los informes:
líneas, barras (verticales u horizontales) y box plot.
"""
from __future__ import annotations

import io

from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

COLOR_REJILLA = "#e5e5e5"
COLOR_TEXTO = "#333333"


def _dibujar_lineas(ax, trazas):
    for t in trazas:
        ax.plot(list(t.x), list(t.y), marker="o", markersize=4, linewidth=1.8,
                color=t.line.color, label=t.name)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))


def _dibujar_barras(ax, trazas, horizontal, agrupadas):
    # Categorías en orden de aparición, comunes a todas las trazas
    categorias = list(dict.fromkeys(c for t in trazas for c in (t.y if horizontal else t.x)))
    acumulado = dict.fromkeys(categorias, 0.0)
    ancho = 0.8 / len(trazas) if agrupadas else 0.8

    for i, t in enumerate(trazas):
        cats, valores = (t.y, t.x) if horizontal else (t.x, t.y)
        valores = [float(v) for v in valores]
        desplazamiento = (i - (len(trazas) - 1) / 2) * ancho if agrupadas else 0
        posiciones = [categorias.index(c) + desplazamiento for c in cats]
        bases = [0.0 if agrupadas else acumulado[c] for c in cats]
        if horizontal:
            ax.barh(posiciones, valores, ancho, left=bases, color=t.marker.color, label=t.name)
        else:
            ax.bar(posiciones, valores, ancho, bottom=bases, color=t.marker.color, label=t.name)
        for c, v in zip(cats, valores):
            acumulado[c] += v

    if horizontal:
        ax.set_yticks(range(len(categorias)), categorias)
    else:
        ax.set_xticks(range(len(categorias)), categorias,
                      rotation=45 if len(categorias) > 10 else 0)


def _dibujar_cajas(ax, trazas):
    for i, t in enumerate(trazas):
        ax.boxplot([[float(v) for v in t.y]], positions=[i], widths=0.5, patch_artist=True,
                   boxprops={"facecolor": t.marker.color, "edgecolor": COLOR_TEXTO},
                   medianprops={"color": COLOR_TEXTO},
                   flierprops={"marker": "o", "markersize": 3, "markeredgecolor": t.marker.color})
    ax.set_xticks(range(len(trazas)), [t.name for t in trazas])


def figura_a_png(fig, ancho_px=1000, alto_px=420) -> bytes:
    """Convierte una figura de Plotly (líneas, barras o cajas) en una imagen PNG."""
    trazas = list(fig.data)
    tipo = trazas[0].type
    horizontal = tipo == "bar" and trazas[0].orientation == "h"

    lienzo = Figure(figsize=(ancho_px / 100, alto_px / 100), dpi=200, layout="constrained")
    ax = lienzo.subplots()

    if tipo in ("scatter", "scattergl"):
        _dibujar_lineas(ax, trazas)
    elif tipo == "bar":
        _dibujar_barras(ax, trazas, horizontal, agrupadas=fig.layout.barmode == "group")
    elif tipo == "box":
        _dibujar_cajas(ax, trazas)
    else:
        raise ValueError(f"Tipo de gráfico no soportado: {tipo}")

    # Aspecto parecido a la plantilla "plotly_white" de la web
    ax.set_xlabel(fig.layout.xaxis.title.text or "", color=COLOR_TEXTO)
    ax.set_ylabel(fig.layout.yaxis.title.text or "", color=COLOR_TEXTO)
    ax.grid(axis="x" if horizontal else "y", color=COLOR_REJILLA)
    ax.set_axisbelow(True)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, labelcolor=COLOR_TEXTO)
    if tipo != "box":
        lienzo.legend(loc="outside lower center", ncols=len(trazas), frameon=False)

    buffer = io.BytesIO()
    lienzo.savefig(buffer, format="png")
    return buffer.getvalue()
