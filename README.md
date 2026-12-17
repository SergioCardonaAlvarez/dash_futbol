# ⚽ Football Data Hub

Aplicación web desarrollada con **Dash + Plotly** para centralizar los datos deportivos de un equipo de fútbol: el rendimiento competitivo (Performance) y la carga física externa (GPS).

Tarea del **Módulo 9** del Máster en Python Avanzado Aplicado al Deporte.

🌐 **App publicada:** <https://dash-futbol-sergio.onrender.com> (la primera carga puede tardar alrededor de un minuto)

---

## 🔐 Acceso

| Usuario | Contraseña |
|---------|------------|
| `admin` | `admin`    |

---

## ✨ Funcionalidades

**Autenticación**
- Login con Flask-Login, sesión con cookie firmada y cierre de sesión (`/logout`).
- Todas las rutas protegidas: sin sesión, cualquier URL redirige a `/login`.

**Navegación y diseño**
- Tres páginas (Home, Performance y GPS) con menú común.
- Dash Bootstrap Components para el layout responsive (el menú se pliega en móvil).
- CSS propio (`assets/style.css`) con la misma paleta que los informes PDF.

**Dashboard de Performance** (fuente: CSV)
- Filtros de fechas, posición y jugadores (filtro encadenado posición → jugadores).
- 4 KPIs y 3 gráficos interactivos: líneas (goles vs xG), barras (top 10 G+A) y dispersión (precisión de pase vs valoración).
- Exportación a PDF con plantilla personalizada.

**Dashboard GPS: carga externa** (fuente: SQLite)
- Filtros específicos del área: métrica, tipo de sesión (MD-4 … MD), fechas, posición y jugadores.
- 4 KPIs y 3 visualizaciones: barras apiladas por microciclo, box plot por día MD y heatmap jugador × microciclo.
- Tabla interactiva **AG Grid** (ordenación, filtros por columna, paginación, resaltado condicional de HSR y exportación a CSV).
- Exportación a PDF.

**Datos e interactividad**
- Callbacks para actualizar KPIs, gráficos y tabla.
- **Dos fuentes de datos**: `performance.csv` (CSV) y `gps.db` (SQLite, filtrado por fechas en la propia consulta SQL).
- **Caché** con Flask-Caching (`@cache.memoize`, 10 minutos).
- **Manejo de errores** (`DataError`): mensajes claros si falta un fichero o los filtros no devuelven datos.
- **Estados de carga** con `dcc.Loading` en gráficos, tabla y generación de PDF.

---

## 📁 Estructura del proyecto

```
dash_futbol/
├── app.py                  # Punto de entrada: Flask, Flask-Login, caché y Dash
├── config.py               # Rutas, credenciales y configuración de caché
├── auth.py                 # Usuario y validación de credenciales
├── components/
│   └── navbar.py           # Menú de navegación
├── pages/                  # Páginas (Dash Pages)
│   ├── login.py
│   ├── home.py
│   ├── performance.py
│   └── gps.py
├── utils/
│   ├── cache.py            # Objeto de caché compartido
│   ├── data_loader.py      # Acceso a las dos fuentes de datos + caché + errores
│   ├── pdf_export.py       # Plantilla de los informes PDF (fpdf2)
│   └── graficos_png.py     # Gráficos del PDF sin Chrome (matplotlib)
├── scripts/
│   └── generar_datos.py    # Genera los datos sintéticos
├── data/                   # performance.csv y gps.db
├── assets/
│   └── style.css           # Estilos personalizados
├── docs/
│   ├── Tarea_Modulo_9_Sergio_Cardona.pdf  # Memoria de la tarea
│   └── capturas/           # Capturas de pantalla de la app
├── requirements.txt
├── Procfile                # Comando de arranque en producción (gunicorn)
├── .python-version         # Versión de Python para el despliegue
└── README.md
```

---

## 📄 Documentación

La memoria de la tarea (funcionalidades, capturas de pantalla, decisiones de diseño, desafíos y soluciones) está en [`docs/Tarea_Modulo_9_Sergio_Cardona.pdf`](docs/Tarea_Modulo_9_Sergio_Cardona.pdf). Las capturas sueltas están en [`docs/capturas/`](docs/capturas/).

---

## 🚀 Instalación y ejecución

1. **Crear y activar el entorno virtual**

   macOS / Linux:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
   Windows:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

2. **Instalar las dependencias**
   ```bash
   pip install -r requirements.txt
   ```

3. **Generar los datos** (opcional: el repositorio ya incluye `data/performance.csv` y `data/gps.db`)
   ```bash
   python scripts/generar_datos.py
   ```

4. **Arrancar la aplicación**
   ```bash
   python app.py
   ```
   Abrir en el navegador: <http://127.0.0.1:8050>

---

## 🌐 Publicación en Render

La app se publica como *Web Service* en [Render](https://render.com), conectado a este repositorio:

| Campo | Valor |
|-------|-------|
| Build Command | `pip install -r requirements.txt` |
| Start Command | `gunicorn app:server --timeout 120` |
| Variable de entorno | `SECRET_KEY` (clave aleatoria para firmar las cookies) |

En el plan gratuito la app se duerme tras 15 minutos sin visitas: la primera carga puede tardar alrededor de un minuto.

---

## 📊 Datos

Los datos son **sintéticos** y se generan con una semilla fija, de modo que siempre salen iguales. Jugadores y rivales son ficticios.

| Fuente | Tipo | Contenido |
|--------|------|-----------|
| `data/performance.csv` | CSV | 16 jornadas (ago-nov 2026): minutos, goles, asistencias, tiros, xG, pases, precisión, duelos y valoración |
| `data/gps.db` | SQLite (tabla `sesiones_gps`) | Sesiones MD-4 a MD: distancia, HSR, sprint, nº sprints, aceleraciones, deceleraciones, velocidad máxima y player load |

Los datos GPS del partido (MD) son coherentes con los minutos jugados del CSV: quien no jugó no tiene registro.

---

## 🛠️ Solución de problemas

- **Los gráficos del PDF se ven algo distintos a los de la web:** kaleido necesita Chrome para convertirlos en imagen. Si no lo encuentra, la app los dibuja con matplotlib. Para usar kaleido, ejecutar `plotly_get_chrome`.
- **"No se encuentra data/…":** ejecutar `python scripts/generar_datos.py`.
- **`ModuleNotFoundError`:** comprobar que el entorno virtual está activado (`(venv)` en la terminal).

---

## 🧰 Tecnologías

Dash · Plotly · Dash Bootstrap Components · Dash AG Grid · Flask-Login · Flask-Caching · pandas · SQLite · fpdf2 · kaleido · matplotlib · gunicorn