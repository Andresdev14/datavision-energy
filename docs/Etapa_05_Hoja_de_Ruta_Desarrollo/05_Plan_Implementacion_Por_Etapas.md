# Etapa 05 — Hoja de Ruta para la Fase de Desarrollo (Sin Código)

> **Proyecto:** DataVision Energy  
> **Propósito:** Organizar la transición ordenada de la **Fase de Planificación** (ya completada) hacia la futura **Fase de Desarrollo**, dividida en **5 sub-etapas incrementales** que respetan exactamente la arquitectura diseñada en la Etapa 02.

---

## Resumen de Sub-Etapas de Implementación

```text
D1: Repositorio, BD y Auth  ──▶  D2: Ingesta y Limpieza (Pandas)  ──▶  D3: ML e IA (Scikit-learn + LLM)
                                                                                  │
D5: Pruebas E2E y Despliegue  ◀──  D4: Frontend React + Gráficas (7 Pantallas) ◀──┘
```

---

## Sub-Etapa D1 — Entorno, Repositorio Git/GitHub y Base de Datos (PostgreSQL)

- **Objetivo:** Preparar la infraestructura base del monorepo, control de versiones, variables de entorno, esquema relacional en PostgreSQL y sistema de autenticación segura.
- **Módulos involucrados:**
  - Raíz del repositorio (`README.md`, `.gitignore`, `.env.example`, `docker-compose.yml`, `.github/workflows/ci.yml`).
  - `backend/app/config.py`, `backend/app/database.py`, `backend/app/models/`, `backend/app/schemas/` (auth), `backend/app/routes/auth_routes.py`, `backend/app/services/auth_service.py`, `backend/app/utils/`.
- **Entregable verificable:** Contenedor local PostgreSQL operativo con tablas (`users`, `datasets`, `cleaning_jobs`, `analysis_results`, `ai_conversations`, `reports`) y endpoints `/auth/register`, `/auth/login`, `/auth/recover` probados en Swagger (`/docs`).
- **Criterio de completitud:** Registro e inicio de sesión funcional con emisión de token JWT y contraseña cifrada con `bcrypt`; código versionado en ramas `main` y `develop` en GitHub.

---

## Sub-Etapa D2 — Backend de Ingesta, APIs Externas y Limpieza (FastAPI + Pandas + NumPy)

- **Objetivo:** Implementar la carga y validación de archivos CSV/Excel, el enriquecimiento climático/tarifario externo y el pipeline de perfilado y limpieza de datos.
- **Módulos involucrados:**
  - `backend/app/routes/dataset_routes.py` y `processing_routes.py`.
  - `backend/app/services/ingestion_service.py` y `cleaning_service.py`.
  - `backend/data/raw/`, `backend/data/processed/`, `backend/data/samples/`.
- **Entregable verificable:** Endpoints para subir archivos `.csv`/`.xlsx`, consultar vista previa y reporte de esquema, sincronizar temperatura/humedad desde **Open-Meteo API**, obtener perfil de nulos/duplicados/outliers y ejecutar la limpieza configurada.
- **Criterio de completitud:** Un dataset de prueba con nulos, duplicados y outliers queda normalizado en `data/processed/` con 100% de completitud y su resumen estadístico persistido en PostgreSQL.

---

## Sub-Etapa D3 — Motor Analítico, Modelos Predictivos e Inteligencia Artificial (Scikit-learn + LLM)

- **Objetivo:** Construir el núcleo de inteligencia analítica: indicadores energéticos, detección de anomalías, pronóstico de demanda y capa interpretativa mediante API de modelo de lenguaje.
- **Módulos involucrados:**
  - `backend/app/routes/analytics_routes.py`, `ai_routes.py` y `report_routes.py`.
  - `backend/app/services/analytics_service.py`, `ml_service.py`, `ai_service.py` y `report_service.py`.
- **Entregable verificable:**
  - Cálculo de KPIs energéticos, comparativa por zona y matriz de calor `Día × Hora`.
  - Detección de consumo fantasma nocturno con `IsolationForest`.
  - Pronóstico a 7–30 días con `GradientBoostingRegressor` (`R²`, `MAE`, intervalos).
  - Resúmenes ejecutivos automáticos, recomendaciones cuantificadas y chat en lenguaje natural vía LLM API.
  - Generación de reportes descargables en **PDF**, **Excel/CSV** y **JSON**.
- **Criterio de completitud:** Todos los endpoints devuelven respuestas JSON validadas por Pydantic con métricas reales del dataset energético y los archivos exportados se descargan sin errores.

---

## Sub-Etapa D4 — Frontend SPA e Integración Completa (React + TypeScript + Plotly/Chart.js)

- **Objetivo:** Traducir el Sistema de Diseño y las 7 pantallas de Figma a componentes React tipados y conectarlos con la API de FastAPI.
- **Módulos involucrados:**
  - `frontend/src/assets/`, `interfaces/`, `services/`, `hooks/`, `layouts/`, `components/` (`common`, `cards`, `charts`, `tables`, `navigation`) y `pages/` (`LoginPage` hasta `ReportsHistoryPage`).
- **Entregable verificable:** Aplicación web navegable con el mismo diseño oscuro de Figma, filtros reactivos, gráficas interactivas (serie temporal + pronóstico, dona, barras y heatmap), chat con IA y descarga real de informes.
- **Criterio de completitud:** El recorrido completo de usuario (`Login → Dashboard → Importación → Procesamiento → Análisis → IA → Informes`) funciona de extremo a extremo contra el backend FastAPI sin errores de TypeScript ni consola.

---

## Sub-Etapa D5 — Validación Integral, CI/CD y Despliegue en la Nube (Cloudflare + AWS)

- **Objetivo:** Asegurar calidad, seguridad y disponibilidad en producción de toda la plataforma DataVision Energy.
- **Módulos involucrados:**
  - `.github/workflows/ci.yml`, pruebas automatizadas (`pytest` en backend, validación TypeScript/build en frontend), configuración de despliegue en **Cloudflare Pages** (frontend) y **AWS** (ECS/EC2 + RDS PostgreSQL + S3).
- **Entregable verificable:** Pipeline CI verde en GitHub Actions y URL pública operativa con HTTPS, CORS restringido y base de datos persistente.
- **Criterio de completitud:** Prueba de extremo a extremo aprobada en entorno desplegado cargando un dataset eléctrico real hasta exportar su informe PDF.
