"""
Genera datos sintéticos para la app:
  - data/performance.csv  -> fuente 1 (CSV): estadísticas de partido por jugador
  - data/gps.db           -> fuente 2 (SQLite): sesiones GPS (entrenos y partidos)

Ejecutar una sola vez desde la carpeta del proyecto:
    python scripts/generar_datos.py
"""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

# Semilla fija: así siempre se generan los mismos datos
rng = np.random.default_rng(42)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Plantilla ficticia (nombre, posición)
# ---------------------------------------------------------------------------
JUGADORES = [
    ("Álex Ribera", "Portero"), ("Marc Soler", "Portero"),
    ("Iván Pastor", "Defensa"), ("Jorge Llopis", "Defensa"),
    ("David Ferrer", "Defensa"), ("Pablo Navarro", "Defensa"),
    ("Hugo Climent", "Defensa"), ("Rubén Martí", "Defensa"),
    ("Sergio Gil", "Centrocampista"), ("Carlos Vidal", "Centrocampista"),
    ("Toni Esteve", "Centrocampista"), ("Raúl Bosch", "Centrocampista"),
    ("Dani Ortega", "Centrocampista"), ("Nico Sanchis", "Centrocampista"),
    ("Javi Moreno", "Delantero"), ("Adrián Peris", "Delantero"),
    ("Lucas Roig", "Delantero"), ("Óscar Calatayud", "Delantero"),
]

RIVALES = ["Real Norte", "Atlético Sur", "CD Levante Mar", "UD Montaña",
           "Racing Costa", "SD Valle", "CF Ribera", "Deportivo Este",
           "Real Oeste", "UD Puerto", "CD Llanura", "Sporting Bahía",
           "CF Sierra", "Unión Huerta", "Athletic Río"]

# Perfil físico medio por posición (por cada 90 min de partido)
PERFIL_GPS = {
    #                distancia(m)  HSR(m)  sprint(m)  vel_max(km/h)
    "Portero":        (5500,        150,     20,        25.0),
    "Defensa":        (9800,        650,     190,       31.5),
    "Centrocampista": (11200,       850,     170,       30.5),
    "Delantero":      (10200,       900,     260,       32.5),
}

# Carga relativa al partido según el día del microciclo
CARGA_MD = {"MD-4": 0.70, "MD-3": 0.85, "MD-2": 0.55, "MD-1": 0.35, "MD": 1.0}

# Un partido cada domingo, de agosto a noviembre de 2026
fechas_partido = pd.date_range("2026-08-16", "2026-11-29", freq="W-SUN")

# ---------------------------------------------------------------------------
# 1) PERFORMANCE (CSV)
# ---------------------------------------------------------------------------
filas_perf = []
for jornada, fecha in enumerate(fechas_partido, start=1):
    rival = RIVALES[(jornada - 1) % len(RIVALES)]
    condicion = "Local" if jornada % 2 else "Visitante"
    goles_favor = int(rng.poisson(1.5))
    goles_contra = int(rng.poisson(1.1))

    for nombre, pos in JUGADORES:
        # Minutos: titulares casi siempre 90, suplentes menos o 0
        if pos == "Portero":
            minutos = 90 if nombre == "Álex Ribera" else 0
        else:
            minutos = int(rng.choice([90, 90, 90, 75, 60, 25, 15, 0]))
        if minutos == 0:
            continue

        f = minutos / 90  # factor de minutos jugados
        ataque = {"Portero": 0.0, "Defensa": 0.3,
                  "Centrocampista": 0.7, "Delantero": 1.5}[pos]
        tiros = int(rng.poisson(1.6 * ataque * f))
        tiros_puerta = int(rng.binomial(tiros, 0.45)) if tiros else 0
        xg = round(float(tiros * rng.uniform(0.05, 0.18)), 2)
        goles = int(rng.binomial(tiros_puerta, 0.35)) if tiros_puerta else 0
        pases = int(rng.normal({"Portero": 28, "Defensa": 52,
                                "Centrocampista": 60, "Delantero": 28}[pos], 8) * f)
        precision = round(float(np.clip(rng.normal(82, 6), 60, 97)), 1)

        filas_perf.append({
            "fecha": fecha.date(), "jornada": jornada, "rival": rival,
            "condicion": condicion, "goles_favor": goles_favor,
            "goles_contra": goles_contra, "jugador": nombre, "posicion": pos,
            "minutos": minutos, "goles": goles,
            "asistencias": int(rng.binomial(1, 0.12 * ataque * f)),
            "tiros": tiros, "tiros_puerta": tiros_puerta, "xg": xg,
            "pases": max(pases, 0), "precision_pases": precision,
            "duelos_ganados": int(rng.poisson(5 * f)),
            "valoracion": round(float(np.clip(rng.normal(6.7, 0.7) + goles * 0.6, 4, 10)), 1),
        })

df_perf = pd.DataFrame(filas_perf)
df_perf.to_csv(DATA_DIR / "performance.csv", index=False)
print(f"performance.csv -> {len(df_perf)} filas")

# ---------------------------------------------------------------------------
# 2) GPS (SQLite)
# ---------------------------------------------------------------------------
# Minutos jugados por (fecha, jugador) para que el GPS del partido sea coherente
minutos_partido = {(str(r.fecha), r.jugador): r.minutos for r in df_perf.itertuples()}

filas_gps = []
for fecha_md in fechas_partido:
    # Microciclo: MD-4 (miércoles) ... MD (domingo)
    for dias_antes, tipo in [(4, "MD-4"), (3, "MD-3"), (2, "MD-2"), (1, "MD-1"), (0, "MD")]:
        fecha = fecha_md - pd.Timedelta(days=dias_antes)
        for nombre, pos in JUGADORES:
            dist, hsr, sprint, vmax = PERFIL_GPS[pos]
            if tipo == "MD":
                minutos = minutos_partido.get((str(fecha.date()), nombre), 0)
                if minutos == 0:
                    continue  # no jugó: no hay registro GPS de partido
                carga = minutos / 90
            else:
                carga = CARGA_MD[tipo]
            ruido = rng.normal(1, 0.08)
            # En entrenos las métricas de alta intensidad bajan más que la distancia
            intensidad = carga if tipo == "MD" else carga ** 1.5
            duracion = minutos + 5 if tipo == "MD" else int(rng.normal(75, 8) * (0.6 + carga * 0.5))
            filas_gps.append({
                "fecha": str(fecha.date()), "jugador": nombre, "posicion": pos,
                "tipo_sesion": tipo, "duracion_min": duracion,
                "distancia_total": round(dist * carga * ruido),
                "hsr": round(hsr * intensidad * rng.normal(1, 0.15)),
                "distancia_sprint": round(max(sprint * intensidad * rng.normal(1, 0.2), 0)),
                "n_sprints": int(rng.poisson(max(sprint / 25 * intensidad, 0.1))),
                "aceleraciones": int(rng.poisson(60 * carga)),
                "deceleraciones": int(rng.poisson(55 * carga)),
                "vel_max": round(float(vmax * (0.85 + 0.15 * carga) * rng.normal(1, 0.03)), 1),
                "player_load": round(float(dist * carga * ruido / 10.5), 1),
            })

df_gps = pd.DataFrame(filas_gps)
with sqlite3.connect(DATA_DIR / "gps.db") as conn:
    df_gps.to_sql("sesiones_gps", conn, if_exists="replace", index=False)
print(f"gps.db (tabla sesiones_gps) -> {len(df_gps)} filas")