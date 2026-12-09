# Etapa 03 — Sistema de Diseño y Diseño UX/UI (Figma)

> **Proyecto:** DataVision Energy  
> **Enlace directo en Figma:** https://www.figma.com/design/NfyLe9zxCoQWyUDoMnLG5i  
> **Páginas correspondientes en Figma:** `01 · Sistema de Diseño` y `02 · Pantallas UX/UI & Prototipo`

---

## 1. Sistema de Diseño (`01 · Sistema de Diseño`)

El sistema de diseño sigue una estética **Dark Analytical SaaS** optimizada para la lectura prolongada de métricas eléctricas, contraste WCAG AA y coherencia entre el frontend en React/TypeScript y las gráficas analíticas.

### Fundamentos (Tokens, Estilos y Componentes Maestros)
- **Colecciones de Variables en Figma:**
  - `Primitives`: escala base de colores (`slate/950` a `slate/50`, `emerald`, `cyan`, `violet`, `amber`, `red`, `green`, `blue`).
  - `Color` (modo `Dark` con alias semánticos): `color/bg/canvas` (`#0B1120`), `color/bg/surface` (`#111827`), `color/bg/card` (`#162032`), `color/bg/elevated` (`#1E293B`), `color/brand/primary` (`#10B981`), `color/brand/secondary` (`#06B6D4`), `color/brand/ai` (`#8B5CF6`), `color/status/warning` (`#F59E0B`) y `color/status/danger` (`#EF4444`).
  - `Layout`: tokens de espaciado (`spacing/xs` a `spacing/2xl`) y radios (`radius/sm` a `radius/full`).
- **8 Estilos Tipográficos (`Inter`):** `Display / Hero` (32px), `Heading / H1` (22px), `Heading / H2` (17px), `Heading / H3` (14px), `KPI / Value` (28px), `Body / Regular` (13px), `Body / Medium` (13px) y `Caption / Label` (11px).
- **3 Estilos de Efectos:** `Elevation / Card`, `Glow / Emerald` y `Glow / AI Violet`.
- **5 Componentes Maestros Reutilizables:**
  1. `Button` (5 variantes: `Primary`, `Secondary`, `AI`, `Ghost`, `Danger`).
  2. `Badge` (4 tonos semánticos: `Success`, `Warning`, `Danger`, `AI`).
  3. `KPI Card` (etiqueta, delta porcentual, cifra principal y subtítulo comparativo).
  4. `Input Field` (etiqueta + caja de texto estilizada).
  5. `Sidebar Nav Item` (variantes `Default` y `Active`).

### Las 9 Secciones del Tablero en Figma
1. **Paleta de colores:** muestras vinculadas a tokens semánticos.
2. **Tipografías:** escala completa en familia `Inter`.
3. **Iconografía:** 12 iconos vectoriales SVG (`dashboard`, `upload`, `sliders`, `chart`, `sparkles`, `file`, `zap`, `alert`, `download`, `search`, `bell`, `logout`).
4. **Botones y estados semánticos:** instancias del componente maestro `Button` y `Badge`.
5. **Campos de entrada:** inputs, selector/filtro de planta y dropzone CSV/Excel.
6. **Tarjetas de indicadores (KPI Cards):** métricas eléctricas reales de ejemplo.
7. **Tablas de datos analíticos:** cabecera fija, filas horarias y badges de estado.
8. **Estilos de gráficas:** serie temporal + pronóstico ML, barras comparativas, dona nativa de distribución y mapa de calor `Día × Hora`.
9. **Menú de navegación:** `Sidebar` fija (`240px`) + `Topbar` (`68px`) reutilizadas en las 6 vistas autenticadas.

---

## 2. Las 7 Pantallas UX/UI (`02 · Pantallas UX/UI & Prototipo` · `1440×900 px`)

| # | Pantalla | Contenido e Indicadores Temáticos (Consumo Energético) |
|---|---|---|
| **01** | **Inicio de sesión** | Pestañas *Iniciar sesión / Crear cuenta*, recuperación de contraseña, acceso SSO corporativo, panel lateral con gráfica en vivo de anomalía HVAC (`+34 kWh`) y métricas de precisión (`94.2% R²`). |
| **02** | **Dashboard principal** | 4 KPIs (`48,920 kWh`, `142.6 kW`, `\$8,316 USD`, `7 alertas`), gráfica *Consumo Real vs. Pronóstico IA*, dona de consumo por subsistema (`HVAC 46%`, `Producción 25%`, `Servidores 16%`, `Iluminación 13%`) y alertas recientes de *Isolation Forest*. |
| **03** | **Importación de datos** | Dropzone drag-and-drop `.csv` / `.xlsx` (`planta_norte_2026.csv`, 52,560 registros), conectores de APIs externas (*Open-Meteo Weather API*, *Tarifas Eléctricas XM/REE*, *IoT MQTT/REST*) y tabla de vista previa con detección de `NULL` y outliers. |
| **04** | **Procesamiento de datos** | 4 KPIs de calidad (`94.2%` completitud, `184` nulos, `23` duplicados, `12` outliers), tabla de perfilado de variables (`timestamp`, `zona_circuito`, `kwh_consumo`, `demanda_kw`, `factor_potencia`, `temperatura_c`, `tarifa_usd_kwh`) y pipeline configurable de limpieza. |
| **05** | **Análisis y visualización** | Barra de filtros (periodo, sede, zona, tarifa), curva de carga horaria + temperatura + banda de pronóstico ML a 7 días (`R² = 0.94`), comparativa por circuito y mapa de calor `Día × Franja Horaria` señalando consumo fantasma nocturno (`00–04h`). |
| **06** | **Inteligencia artificial** | Chat en lenguaje natural sobre el dataset, resumen ejecutivo automático, 3 recomendaciones priorizadas con ahorro mensual estimado (`+\$390`, `+\$185`, `+\$105/mes`) y desempeño del modelo `GradientBoostingRegressor` (`R² = 0.94`, `MAE = 2.8 kWh`, pico proyectado `154.0 kW`). |
| **07** | **Informes e historial** | KPIs de reportes (`24 reportes`, `\$4,820 USD` ahorrados), generador rápido con selector de secciones y exportación directa en **PDF**, **Excel/CSV** y **JSON**, más tabla histórica de análisis anteriores. |
