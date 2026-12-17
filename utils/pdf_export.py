"""
Generación de informes PDF con plantilla personalizada (librería fpdf2).
Los gráficos de Plotly se convierten a imagen PNG con kaleido y, si no hay Chrome
(por ejemplo, en el servidor publicado), con la alternativa de graficos_png.py.
"""
from __future__ import annotations

import io
from datetime import datetime

from fpdf import FPDF
from fpdf.enums import XPos, YPos
from fpdf.fonts import FontFace

from utils.graficos_png import figura_a_png

# Paleta corporativa del informe
COLOR_PRIMARIO = (20, 20, 20)     # negro
COLOR_ACENTO = (255, 127, 14)     # naranja
COLOR_GRIS = (110, 110, 110)
COLOR_FONDO = (245, 245, 245)


class InformePDF(FPDF):
    """Plantilla A4 con cabecera y pie propios en todas las páginas."""

    def __init__(self, titulo):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.titulo = titulo
        self.set_margins(12, 32, 12)
        self.set_auto_page_break(auto=True, margin=18)

    # --- Cabecera y pie (fpdf2 los llama solos en cada página) -------------
    def header(self):
        # Banda negra + línea naranja
        self.set_fill_color(*COLOR_PRIMARIO)
        self.rect(0, 0, 210, 24, style="F")
        self.set_fill_color(*COLOR_ACENTO)
        self.rect(0, 24, 210, 1.5, style="F")
        # Título de la app y del informe
        self.set_text_color(255, 255, 255)
        self.set_xy(12, 6)
        self.set_font("Helvetica", "B", 16)
        self.cell(0, 7, "Football Data Hub", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("Helvetica", "", 10)
        self.cell(0, 6, self.titulo)
        # Fecha de generación a la derecha
        self.set_xy(-72, 9)
        self.set_font("Helvetica", "", 9)
        self.cell(60, 6, f"Generado: {datetime.now():%d/%m/%Y %H:%M}", align="R")
        # Volvemos al cuerpo
        self.set_text_color(0, 0, 0)
        self.set_y(32)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(*COLOR_GRIS)
        self.cell(0, 6, "Informe generado automáticamente. Uso interno.", align="L")
        self.set_y(-12)
        self.cell(0, 6, f"Página {self.page_no()}/{{nb}}", align="R")

    # --- Bloques reutilizables --------------------------------------------
    def titulo_seccion(self, texto):
        self.ln(3)
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(*COLOR_PRIMARIO)
        self.cell(0, 8, texto, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*COLOR_ACENTO)
        self.set_line_width(0.6)
        self.line(self.l_margin, self.get_y(), self.l_margin + 30, self.get_y())
        self.ln(3)
        self.set_text_color(0, 0, 0)

    def texto(self, contenido, tamano=9, color=COLOR_GRIS):
        self.set_font("Helvetica", "", tamano)
        self.set_text_color(*color)
        self.multi_cell(0, 5, contenido, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(0, 0, 0)

    def fila_kpis(self, kpis):
        """Dibuja una fila de tarjetas: {"Etiqueta": valor, ...}."""
        ancho = self.epw / len(kpis)
        y = self.get_y()
        for i, (etiqueta, valor) in enumerate(kpis.items()):
            x = self.l_margin + i * ancho
            self.set_fill_color(*COLOR_FONDO)
            self.rect(x + 1, y, ancho - 2, 20, style="F")
            self.set_fill_color(*COLOR_ACENTO)
            self.rect(x + 1, y, ancho - 2, 1.2, style="F")
            self.set_xy(x + 1, y + 3)
            self.set_font("Helvetica", "", 8)
            self.set_text_color(*COLOR_GRIS)
            self.cell(ancho - 2, 5, etiqueta.upper(), align="C")
            self.set_xy(x + 1, y + 9)
            self.set_font("Helvetica", "B", 15)
            self.set_text_color(*COLOR_PRIMARIO)
            self.cell(ancho - 2, 8, str(valor), align="C")
        self.set_text_color(0, 0, 0)
        self.set_y(y + 24)

    def grafico(self, fig, alto_px=420):
        """Inserta una figura de Plotly. Sin kaleido/Chrome, usa la alternativa ligera."""
        try:
            png = fig.to_image(format="png", width=1000, height=alto_px, scale=2)
        except Exception:  # Chrome no disponible
            try:
                png = figura_a_png(fig, 1000, alto_px)
            except Exception as e:
                self.texto(f"Gráfico no disponible: no se pudo convertir a imagen ({e}).")
                return
        alto_mm = self.epw * alto_px / 1000
        if self.get_y() + alto_mm > self.h - 18:  # si no cabe, página nueva
            self.add_page()
        self.image(io.BytesIO(png), x=self.l_margin, w=self.epw)
        self.ln(2)

    def tabla(self, df):
        """Tabla con cabecera oscura y filas alternas."""
        self.set_font("Helvetica", "", 8)
        estilo_cabecera = FontFace(emphasis="BOLD", color=(255, 255, 255),
                                   fill_color=COLOR_PRIMARIO)
        with self.table(headings_style=estilo_cabecera, line_height=6,
                        text_align="CENTER", cell_fill_color=COLOR_FONDO,
                        cell_fill_mode="ROWS", borders_layout="HORIZONTAL_LINES") as t:
            fila = t.row()
            for columna in df.columns:
                fila.cell(str(columna))
            for _, registro in df.iterrows():
                fila = t.row()
                for valor in registro:
                    fila.cell(str(valor))


def generar_informe(titulo, filtros_texto, kpis, figuras, tabla_df=None, titulo_tabla="Detalle"):
    """
    Construye el informe completo y devuelve los bytes del PDF.
      figuras: lista de tuplas (título, figura_plotly)
    """
    pdf = InformePDF(titulo)
    pdf.add_page()

    pdf.texto(filtros_texto)
    pdf.titulo_seccion("Indicadores clave")
    pdf.fila_kpis(kpis)

    for titulo_fig, fig in figuras:
        pdf.titulo_seccion(titulo_fig)
        pdf.grafico(fig)

    if tabla_df is not None and not tabla_df.empty:
        pdf.add_page()
        pdf.titulo_seccion(titulo_tabla)
        pdf.tabla(tabla_df)

    return bytes(pdf.output())