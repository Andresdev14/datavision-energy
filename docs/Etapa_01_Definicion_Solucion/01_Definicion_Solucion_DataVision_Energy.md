# DataVision Energy — Documento de Definición, Arquitectura y Diseño UX/UI

> **Proyecto:** DataVision — Plataforma Inteligente de Análisis de Datos  
> **Fase:** Planificación, Arquitectura y Diseño UX/UI *(Sin escritura de código)*  
> **Versión:** 1.0  
> **Lema:** *DataVision Energy: transforma datos eléctricos en eficiencia, ahorro y decisiones inteligentes.*

---

## 1. Definición de la Solución

### 1.1 Nombre de la Plataforma
**DataVision Energy**

### 1.2 Área de Análisis Seleccionada
**Consumo energético y eficiencia eléctrica** en edificaciones comerciales, campus universitarios e instalaciones industriales ligeras (análisis de curvas de carga horaria, detección de desperdicios/consumo fantasma, correlación climática y predicción de demanda eléctrica).

### 1.3 Problema que Busca Resolver
Las organizaciones y administradores de instalaciones suelen recibir únicamente facturas eléctricas mensuales consolidadas, lo que impide identificar **cuándo, dónde y por qué** ocurren sobrecostos energéticos. Entre los problemas críticos actuales se encuentran:

1. **Desperdicio invisible (consumo fantasma):** Equipos de climatización (HVAC), iluminación o maquinaria que permanecen activos en horarios nocturnos o fines de semana sin ocupación.
2. **Penalizaciones por picos de demanda:** Sobrecargas puntuales en horas pico que incrementan de forma desproporcionada la tarifa eléctrica mensual.
3. **Datos dispersos y sin depurar:** Registros exportados en archivos CSV/Excel desde medidores inteligentes con marcas de tiempo inconsistentes, lecturas faltantes (cortes de telemetría) y valores atípicos por fallos de sensor.
4. **Falta de capacidad predictiva e interpretativa:** Los equipos operativos carecen de herramientas accesibles que combinen modelos de *Machine Learning* (para anticipar la demanda) con explicaciones claras en lenguaje natural para directivos no técnicos.

**DataVision Energy** centraliza la importación, limpieza automatizada, análisis visual, detección de anomalías, pronóstico predictivo e interpretación mediante inteligencia artificial en una única plataforma web.

---

### 1.4 Conjunto de Datos (Dataset) y Fuentes Externas

La plataforma está diseñada para operar tanto con archivos estructurados locales (**CSV** y **Excel `.xlsx`**) como con fuentes externas vía **API REST**:

#### A. Conjunto de datos principal (Archivos CSV / Excel)
- **Referencia pública realista:** *Smart Building & Hourly Electric Power Consumption Dataset* (basado en los repositorios abiertos **UCI Individual Household / Commercial Electric Power Consumption** y **ASHRAE Great Energy Predictor III** de Kaggle), estructurado en registros horarios por circuito/zona de una edificación multipropósito durante 12 meses (~52,560 registros por sede).
- **Diccionario de variables del dataset:**

| Variable | Tipo | Unidad | Descripción | Rol analítico |
|---|---|---|---|---|
| `timestamp` | `datetime` (ISO 8601) | Fecha/Hora | Marca temporal de lectura horaria | Eje temporal, estacionalidad |
| `sede_id` | `string` (categórico) | Código | Identificador de edificio o planta (ej. `PLANTA-NORTE`) | Filtro y agrupación |
| `zona_circuito` | `string` (categórico) | Categoría | Área o subsistema (`HVAC`, `Iluminación`, `Producción`, `Servidores`, `Oficinas`) | Desglose y benchmarking |
| `kwh_consumo` | `float` | kWh | Energía eléctrica consumida en la hora | Variable objetivo (target) |
| `demanda_kw` | `float` | kW | Potencia activa máxima registrada en el intervalo | Detección de picos |
| `factor_potencia` | `float` | 0.0 – 1.0 | Eficiencia de potencia eléctrica (cos φ) | Alerta de penalización reactiva |
| `tarifa_usd_kwh` | `float` | USD/kWh | Tarifa dinámica según franja (Valle / Llano / Pico) | Cálculo de costos y ahorros |
| `ocupacion_pct` | `float` | % (0–100) | Porcentaje estimado de ocupación de la zona | Detección de consumo fantasma |
| `temperatura_c` | `float` | °C | Temperatura ambiente exterior (enriquecida por API) | Variable explicativa (feature ML) |
| `humedad_pct` | `float` | % | Humedad relativa exterior (enriquecida por API) | Variable explicativa (feature ML) |

#### B. Fuentes de datos externas (APIs REST)
1. **Open-Meteo Weather API (gratuita, sin clave):** Enriquecimiento automático de temperatura y humedad histórica y pronosticada a 7 días para correlacionar el consumo de climatización (HVAC) con el clima y alimentar los modelos predictivos.
2. **API de Tarifas Eléctricas / Operador de Red (ej. XM / REE / esquema tarifario configurable):** Consulta de franjas horarias (Hora Pico, Llano, Valle) y factores de emisión de CO₂ por kWh generado.

---

### 1.5 Información que se Espera Obtener

A partir del procesamiento y análisis de los datos, la plataforma generará:

1. **Diagnóstico de calidad de datos:** Porcentaje de completitud, conteo de valores faltantes por columna, registros duplicados, saltos temporales y valores atípicos de sensores.
2. **Estadísticas descriptivas y KPIs energéticos:** Consumo acumulado (kWh), demanda pico (kW), costo eléctrico estimado (USD), factor de potencia promedio, huella de carbono estimada (kg CO₂e) y variación porcentual respecto al periodo anterior.
3. **Perfiles de carga y patrones temporales:** Mapas de calor (*Día de la semana × Hora del día*) que evidencian consumo base nocturno y horas de mayor intensidad energética.
4. **Detección automática de anomalías y desperdicios:** Identificación de picos inusuales o consumo elevado con ocupación cercana a 0% mediante **Isolation Forest** y umbrales estadísticos (Z-score / IQR).
5. **Pronósticos de demanda energética:** Predicción del consumo horario/diario para los próximos 7 a 30 días (con bandas de confianza y métricas `R²`, `MAE` y `RMSE`) usando **Scikit-learn** (*Random Forest / Gradient Boosting Regressor*).
6. **Interpretaciones y resúmenes ejecutivos mediante IA (LLM):** Explicaciones en lenguaje claro de por qué subió o bajó el consumo, causas probables de las anomalías, recomendaciones cuantificadas en ahorro (kWh y USD/mes) y respuestas conversacionales a preguntas del usuario sobre sus datos.

---

### 1.6 Decisiones que Ayudará a Tomar la Aplicación

| Área de decisión | Insight provisto por DataVision Energy | Acción / Decisión concreta |
|---|---|---|
| **Reducción de desperdicios** | Detección de consumo base nocturno anómalo en zona HVAC (01:00–05:00 con 0% ocupación). | Reprogramar horarios de apagado automático de climatización, ahorrando entre 12% y 18% del gasto mensual. |
| **Control de picos tarifarios** | Pronóstico predictivo alerta superación de 150 kW el jueves entre 14:00 y 16:00 por ola de calor. | Desplazar cargas no críticas (compresores/hornos/carga de baterías) a horario valle para evitar penalizaciones. |
| **Mantenimiento predictivo** | Degradación sostenida del factor de potencia (`< 0.85`) y picos erráticos en un circuito específico. | Programar revisión técnica preventiva de motores o banco de capacitores antes de una falla mayor. |
| **Presupuesto y compras** | Proyección mensual de kWh y costo total con intervalo de confianza según pronóstico climático. | Planificar presupuesto energético trimestral y negociar contratos de compra de energía o dimensionar paneles solares. |
| **Sostenibilidad (ESG)** | Cálculo automático de emisiones evitables de CO₂ por zona y reporte exportable. | Documentar avances de eficiencia energética para certificaciones ambientales e informes directivos. |

---

### 1.7 Correspondencia con las 6 Funcionalidades Clave de DataVision

| # | Módulo Funcional | Implementación específica en DataVision Energy |
|---|---|---|
| 1 | **Importación de datos** | Carga drag-and-drop de `.csv` y `.xlsx`, sincronización con Open-Meteo / API de tarifas, vista previa tabular de filas reales y validación automática de esquema. |
| 2 | **Procesamiento de información** | Perfilado por variable, detección de nulos/duplicados/outliers, pipeline configurable de limpieza (interpolación temporal, normalización ISO, recorte IQR) y estadísticas descriptivas con `pandas` + `NumPy`. |
| 3 | **Análisis y visualización** | Gráficas interactivas (`Plotly` / `Chart.js`) con filtros por fecha, sede, circuito y franja tarifaria: curva temporal real vs. pronóstico, barras comparativas por zona y mapa de calor horario. |
| 4 | **Inteligencia y predicciones** | Detección de anomalías con `IsolationForest`, segmentación de perfiles diarios con `KMeans` y predicción de demanda kWh con `GradientBoostingRegressor` (`scikit-learn`). |
| 5 | **Interpretación mediante IA** | Integración con API de modelos de lenguaje (LLM) alimentada con estadísticas estructuradas del backend: chat en lenguaje natural, resumen ejecutivo automático y tarjetas de recomendaciones priorizadas. |
| 6 | **Informes e historial** | Generación de reportes ejecutivos configurables, exportación en **PDF**, **Excel/CSV** y **JSON**, y consulta del historial completo de análisis guardados en **PostgreSQL**. |

---

## 2. Diseño de Arquitectura del Proyecto

### 2.1 Stack Tecnológico Oficial

| Capa / Área | Tecnologías | Responsabilidad principal |
|---|---|---|
| **Frontend** | React + TypeScript + Tailwind CSS + Vite | Interfaz web SPA, formularios, tablas, filtros y experiencia de usuario responsiva. |
| **Visualización** | Plotly.js / Chart.js | Gráficas interactivas de series temporales, mapas de calor, barras y pronósticos. |
| **Backend** | Python 3.12 + FastAPI + Pydantic + SQLAlchemy | API RESTful de alto rendimiento, validación de contratos, autenticación JWT y orquestación. |
| **Procesamiento de datos** | pandas + NumPy | Ingesta CSV/Excel, limpieza, imputación, agregaciones temporales y estadística descriptiva. |
| **Análisis predictivo** | scikit-learn | Detección de anomalías (Isolation Forest), clustering (K-Means) y forecasting (Gradient Boosting / Random Forest). |
| **Inteligencia artificial** | APIs de modelos de lenguaje (Gemini / OpenAI API) | Explicaciones en lenguaje natural, resúmenes automáticos, recomendaciones y chat analítico. |
| **Base de datos** | PostgreSQL | Persistencia relacional de usuarios, metadatos de datasets, ejecuciones, insights e historial de informes. |
| **Control de versiones** | Git + GitHub (GitHub Actions) | Control de ramas (`main`, `develop`, `feature/*`), revisión de PRs e integración continua. |
| **Despliegue** | Cloudflare Pages (Frontend) + AWS ECS/RDS/S3 (Backend y BD) | Alojamiento escalable, CDN global, HTTPS y almacenamiento seguro de archivos. |

---

### 2.2 Estructura de Carpetas y Responsabilidades

> Ver diagrama visual editable en [02_Estructura_Carpetas_DataVision.drawio](file:///C:/Users/biosa/.gemini/antigravity/scratch/DataVision-Energy-Planificacion/Etapa_02_Arquitectura_Proyecto/02_Estructura_Carpetas_DataVision.drawio).

```text
datavision-energy/
├── frontend/                           # Aplicación SPA en React + TypeScript
│   ├── public/                         # Archivos estáticos públicos (favicon, manifest)
│   ├── src/
│   │   ├── assets/                     # Logotipos SVG, iconos personalizados, ilustraciones e imágenes
│   │   ├── components/                 # Componentes UI reutilizables y atómicos
│   │   │   ├── common/                 # Button, Input, Select, Modal, Badge, Spinner, EmptyState
│   │   │   ├── cards/                  # KpiCard, AlertCard, RecommendationCard, DatasetCard
│   │   │   ├── charts/                 # LoadForecastChart, ZoneBarChart, WasteHeatmap, DonutChart
│   │   │   ├── tables/                 # DataPreviewTable, VariableProfileTable, ReportHistoryTable
│   │   │   └── navigation/             # Sidebar, Topbar, Breadcrumbs, UserMenu
│   │   ├── pages/                      # Vistas principales (1 a 1 con las 7 pantallas del prototipo)
│   │   │   ├── LoginPage.tsx           # 01. Inicio de sesión, registro y recuperación
│   │   │   ├── DashboardPage.tsx       # 02. Dashboard principal con KPIs y alertas
│   │   │   ├── DataImportPage.tsx      # 03. Carga CSV/Excel y conectores de APIs externas
│   │   │   ├── DataProcessingPage.tsx  # 04. Perfilado de variables y limpieza de datos
│   │   │   ├── AnalyticsPage.tsx       # 05. Gráficas interactivas, filtros y comparaciones
│   │   │   ├── AiInsightsPage.tsx      # 06. Chat en lenguaje natural, predicciones y recomendaciones
│   │   │   └── ReportsHistoryPage.tsx  # 07. Generación, historial y exportación de informes
│   │   ├── layouts/                    # Plantillas estructurales (AuthLayout, DashboardLayout)
│   │   ├── services/                   # Clientes HTTP (Axios/Fetch) para consumir la API FastAPI
│   │   │   ├── apiClient.ts            # Instancia base, interceptores JWT y manejo de errores
│   │   │   ├── authService.ts          # Login, registro y recuperación de contraseña
│   │   │   ├── datasetService.ts       # Carga de archivos, vista previa y fuentes externas
│   │   │   ├── processingService.ts    # Perfilado de calidad y ejecución de limpieza
│   │   │   ├── analyticsService.ts     # Consulta de KPIs, series temporales y anomalías
│   │   │   ├── aiService.ts            # Consultas conversacionales, resumen y recomendaciones IA
│   │   │   └── reportService.ts        # Creación, listado y descarga de informes (PDF/CSV/JSON)
│   │   ├── hooks/                      # Custom hooks React (useAuth, useDataset, useFilters, useAiChat)
│   │   ├── interfaces/                 # Tipos e interfaces TypeScript (User, Dataset, KpiMetric, ForecastPoint, Report)
│   │   ├── App.tsx                     # Configuración de rutas y proveedores globales
│   │   └── main.tsx                    # Punto de entrada del árbol React
│   ├── package.json                    # Dependencias frontend y scripts de desarrollo/build
│   ├── tsconfig.json                   # Configuración estricta de compilación TypeScript
│   └── vite.config.ts                  # Configuración del empaquetador Vite y proxy local
│
├── backend/                            # API REST y motor analítico en Python + FastAPI
│   ├── app/
│   │   ├── routes/                     # Controladores HTTP (routers FastAPI por dominio)
│   │   │   ├── auth_routes.py          # POST /auth/login, /register, /recover
│   │   │   ├── dataset_routes.py       # POST /datasets/upload, /sync-api, GET /{id}/preview
│   │   │   ├── processing_routes.py    # GET /processing/{id}/profile, POST /clean
│   │   │   ├── analytics_routes.py     # GET /analytics/{id}/kpis, /charts, /anomalies, /forecast
│   │   │   ├── ai_routes.py            # POST /ai/{id}/chat, /summary, /recommendations
│   │   │   └── report_routes.py        # POST /reports/generate, GET /reports, GET /{id}/export
│   │   ├── services/                   # Lógica de negocio y motores de procesamiento/ML/IA
│   │   │   ├── auth_service.py         # Hashing de contraseñas (bcrypt) y emisión de JWT
│   │   │   ├── ingestion_service.py    # Lectura CSV/Excel y consumo de Open-Meteo / tarifas API
│   │   │   ├── cleaning_service.py     # Limpieza pandas/NumPy (nulos, duplicados, outliers, ISO dates)
│   │   │   ├── analytics_service.py    # Agregaciones, correlaciones, KPIs y heatmap horario
│   │   │   ├── ml_service.py           # Modelos scikit-learn (IsolationForest, GradientBoosting)
│   │   │   ├── ai_service.py           # Construcción de prompts seguros y llamadas a LLM API
│   │   │   └── report_service.py       # Compilación y exportación de informes PDF/Excel/CSV
│   │   ├── schemas/                    # Contratos Pydantic (validación de Request y Response DTOs)
│   │   ├── models/                     # Entidades ORM SQLAlchemy para tablas de PostgreSQL
│   │   ├── utils/                      # Helpers transversales (validadores, formateadores, manejo de archivos, logging)
│   │   ├── config.py                   # Carga tipada de variables de entorno (.env)
│   │   ├── database.py                 # Conexión, pool de sesiones y migraciones PostgreSQL
│   │   └── main.py                     # Inicialización de FastAPI, CORS y registro de routers
│   ├── data/                           # Almacenamiento local de desarrollo y datasets de prueba
│   │   ├── raw/                        # Archivos CSV/Excel originales cargados
│   │   ├── processed/                  # Datasets depurados y enriquecidos listos para ML
│   │   └── samples/                    # Dataset de demostración de DataVision Energy
│   ├── requirements.txt                # Dependencias Python (fastapi, uvicorn, pandas, numpy, scikit-learn, etc.)
│   └── pyproject.toml                  # Metadatos del paquete, reglas de linting y formato
│
├── docs/                               # Documentación técnica y de diseño del proyecto
│   ├── 01_definicion_solucion.md       # Documento maestro de definición y requisitos
│   ├── 02_estructura_carpetas.drawio   # Diagrama de organización del repositorio
│   ├── 03_diagrama_arquitectura.drawio # Diagrama de comunicación entre capas y servicios
│   └── figma_links.md                  # Enlaces al sistema de diseño y prototipo navegable
│
├── .github/
│   └── workflows/
│       └── ci.yml                      # Pipeline CI/CD en GitHub Actions (lint, validación y despliegue)
├── .env.example                        # Plantilla de variables de entorno (BD, JWT, API keys LLM)
├── .gitignore                          # Exclusión de node_modules, venv, .env, datos sensibles
├── docker-compose.yml                  # Orquestación local reproducible (Frontend + Backend + PostgreSQL)
└── README.md                           # Guía general del proyecto, instalación, arquitectura y uso
```

---

### 2.3 Comunicación Entre Componentes del Sistema (Arquitectura en 4 Capas)

> Ver diagrama visual editable en [03_Diagrama_Arquitectura_DataVision.drawio](file:///C:/Users/biosa/.gemini/antigravity/scratch/DataVision-Energy-Planificacion/Etapa_02_Arquitectura_Proyecto/03_Diagrama_Arquitectura_DataVision.drawio).

1. **FRONTEND (React + TypeScript — Cloudflare Pages):**
   - Presenta la interfaz gráfica (formularios de carga, filtros dinámicos, tablas paginadas y gráficas interactivas con Plotly/Chart.js).
   - Se comunica exclusivamente con el Backend mediante peticiones **HTTPS REST/JSON** autenticadas con **Bearer JWT** (y `multipart/form-data` para subida de archivos CSV/Excel).
2. **BACKEND (Python + FastAPI — AWS ECS/EC2):**
   - Expone los endpoints RESTful (`/api/v1/*`), valida entradas y salidas con **Pydantic Schemas** y delega cada operación a su servicio correspondiente.
   - Orquesta de forma desacoplada el motor de análisis de datos, la base de datos y las APIs externas.
3. **ANÁLISIS DE DATOS Y ML (Pandas + NumPy + Scikit-learn):**
   - Recibe los archivos cargados y los enriquece con variables climáticas externas.
   - Ejecuta limpieza, imputación, estadística descriptiva, detección de anomalías (**Isolation Forest**), perfilado horario y predicción de demanda energética (**Gradient Boosting / Random Forest**).
   - Devuelve estructuras agregadas y métricas listas para serialización JSON y consumo del motor de IA.
4. **DATOS Y SERVICIOS EXTERNOS (PostgreSQL + APIs de IA + APIs Externas):**
   - **PostgreSQL (AWS RDS):** Almacena cuentas de usuario, metadatos de datasets, logs de limpieza, resultados analíticos cacheados, conversaciones con IA e historial de informes exportados.
   - **Almacenamiento de Archivos (AWS S3 / volumen `data/`):** Guarda archivos originales (`raw`) y depurados (`processed`).
   - **APIs de IA (LLM):** Recibe resúmenes estadísticos estructurados (sin exponer filas crudas innecesarias) junto con las consultas del usuario para devolver explicaciones, resúmenes ejecutivos y recomendaciones de ahorro energético.
   - **APIs Externas (Open-Meteo / Tarifas):** Proveen temperatura, humedad y franjas tarifarias para enriquecer las series de consumo.

---

## 3. Sistema de Diseño (Design System)

El sistema de diseño de **DataVision Energy** fue construido en Figma bajo una estética **Dark Analytical SaaS** orientada a lectura prolongada de datos, alto contraste WCAG AA y semántica energética clara:

### 3.1 Paleta de Colores (Variables Semánticas en Figma)

| Categoría | Token | Hex | Uso principal |
|---|---|---|---|
| **Fondos (Surfaces)** | `color/bg/canvas` | `#0B1120` | Fondo principal de la aplicación |
| | `color/bg/surface` | `#111827` | Tarjetas KPI, paneles de gráficas y sidebar |
| | `color/bg/elevated` | `#1E293B` | Inputs, encabezados de tabla, hover y elementos elevados |
| **Bordes** | `color/border/subtle` | `#273549` | Divisores y contornos de tarjetas |
| | `color/border/strong` | `#334155` | Inputs activos y límites de secciones |
| **Marca y Acentos** | `color/brand/primary` | `#10B981` | **Electric Emerald** — CTA principal, eficiencia, ahorro energético |
| | `color/brand/secondary` | `#06B6D4` | **Energy Cyan** — Series de pronóstico ML, enlaces y elementos activos |
| | `color/brand/ai` | `#8B5CF6` | **AI Violet** — Módulo de IA, badges inteligentes y chat analítico |
| **Estados Semánticos** | `color/status/success` | `#22C55E` | Tendencias favorables, validaciones exitosas, dataset limpio |
| | `color/status/warning` | `#F59E0B` | **Solar Amber** — Alertas de pico de demanda, nulos moderados |
| | `color/status/danger` | `#EF4444` | Anomalías críticas, desperdicio nocturno, errores de esquema |
| **Tipografía** | `color/text/primary` | `#F8FAFC` | Títulos, valores KPI y contenido principal |
| | `color/text/secondary` | `#94A3B8` | Etiquetas, subtítulos, ejes de gráficas y descripciones |
| | `color/text/muted` | `#64748B` | Placeholders, marcas de tiempo y texto auxiliar |

### 3.2 Tipografía
- **Familia principal:** `Inter` (Regular 400, Medium 500, Semi Bold 600, Bold 700).
- **Escala tipográfica (Text Styles en Figma):**
  - `Display / Hero`: 32px · Bold · Line Height 40px (Portada y cabecera Auth)
  - `Heading / H1`: 24px · Bold · Line Height 32px (Títulos de pantalla)
  - `Heading / H2`: 18px · Semi Bold · Line Height 26px (Títulos de paneles/gráficas)
  - `Heading / H3`: 15px · Semi Bold · Line Height 22px (Subsecciones y tarjetas)
  - `KPI / Value`: 28px · Bold · Line Height 34px (Indicadores numéricos clave)
  - `Body / Regular`: 14px · Regular · Line Height 20px (Texto general y respuestas IA)
  - `Body / Medium`: 14px · Medium · Line Height 20px (Botones, menú y celdas clave)
  - `Caption / Label`: 12px · Medium · Line Height 16px (Badges, ejes, metadatos)

### 3.3 Componentes del Sistema
1. **Iconografía:** Set vectorial SVG coherente (20px/24px, trazo `1.75px` redondeado) para Dashboard, Importación, Procesamiento, Análisis, IA, Informes, Rayo/Energía, Alerta, Descarga y Usuario.
2. **Botones:** Variantes `Primary` (Emerald), `Secondary` (Slate outline), `AI Accent` (Violet), `Ghost` y `Danger`, en tamaños `MD (40px)` y `SM (32px)`.
3. **Campos de entrada:** Input de texto, Email/Password, Barra de búsqueda, Select/Dropdown de filtros, Selector de rango de fechas, Dropzone de archivos CSV/Excel y Toggle Switch de limpieza.
4. **Tarjetas de indicadores (KPI Cards):** Contenedor con icono temático, etiqueta, cifra principal destacada, pill de variación (`-8.4%`, `+3.2%`) y referencia comparativa.
5. **Tablas de datos:** Cabecera fija `#1E293B`, filas con divisores sutiles `#273549`, badges semánticos de estado/calidad y barra de paginación.
6. **Estilos de gráficas:** Curva de carga + pronóstico ML (línea sólida Emerald + línea punteada Cyan + puntos rojos de anomalía), barras comparativas horizontales/verticales, dona de distribución por zona y mapa de calor horario (`Día × Hora`).
7. **Menú de navegación:** Sidebar fija de `240px` con logotipo **DataVision Energy**, los 6 módulos principales con indicador activo lateral, estado del dataset activo y perfil de usuario + Topbar de `64px` con título de vista, selector de dataset y notificaciones.

---

## 4. Pantallas UX/UI y Recorrido del Prototipo Interactivo

Todas las pantallas (resolución desktop `1440×900 px`) y sus conexiones navegables se encuentran implementadas en el archivo de **Figma** (*DataVision Energy — Diseño UX/UI, Sistema de Diseño y Prototipo*):

1. **`01 · Inicio de sesión`:** Acceso con correo/contraseña, pestañas de *Iniciar sesión / Registrarse / Recuperar contraseña*, acceso SSO y panel lateral con propuesta de valor de DataVision Energy.
2. **`02 · Dashboard principal`:** Resumen ejecutivo con 4 KPIs energéticos (`48,920 kWh`, `142.6 kW`, `$8,316 USD`, `7 Anomalías`), gráfica principal *Consumo Real vs. Pronóstico IA*, distribución por zona, alertas recientes de desperdicio y acceso rápido a importar datos.
3. **`03 · Importación de datos`:** Zona drag-and-drop para CSV/Excel, conectores activos de APIs externas (*Open-Meteo Clima* y *API Tarifas Eléctricas*), resumen de validación de esquema (10 columnas válidas, 52,560 filas) y vista previa tabular real.
4. **`04 · Procesamiento de datos`:** Indicadores de salud del dataset (`94.2% completitud`, `184 valores faltantes`, `23 duplicados`, `12 outliers`), tabla de perfilado de las variables energéticas y panel derecho con pipeline configurable de limpieza.
5. **`05 · Análisis y visualización`:** Barra de filtros (fecha, planta, tarifa, variable), tendencia temporal con pronóstico Scikit-learn a 7 días y anomalías resaltadas, comparativa de consumo por circuito y mapa de calor *Día × Hora* evidenciando consumo fantasma nocturno.
6. **`06 · Inteligencia artificial`:** Chat interactivo en lenguaje natural sobre el dataset energético, resumen ejecutivo automático, 3 tarjetas de recomendaciones priorizadas con ahorro estimado en kWh y USD/mes, y panel de desempeño del modelo predictivo (`R² = 0.94`, `MAE = 2.8 kWh`).
7. **`07 · Informes e historial`:** Configurador rápido de reportes, opciones de exportación directa (**PDF**, **Excel/CSV**, **JSON**) e historial de análisis previos con fecha, dataset, anomalías detectadas y acciones de descarga.

### Flujo Principal Conectado en el Prototipo
`01 Inicio de sesión` → *(clic en "Iniciar sesión")* → `02 Dashboard principal` → *(clic en "Importar datos")* → `03 Importación de datos` → *(clic en "Procesar información")* → `04 Procesamiento de datos` → *(clic en "Aplicar limpieza y analizar")* → `05 Análisis y visualización` → *(clic en "Consultar insights IA")* → `06 Inteligencia artificial` → *(clic en "Generar informe")* → `07 Informes e historial` *(+ navegación libre desde la Sidebar en todas las pantallas y cierre de sesión hacia `01 Inicio de sesión`)*.
