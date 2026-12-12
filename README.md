# DataVision Energy (`v1.2.0`)

Plataforma inteligente de análisis, detección de desperdicios, simulación What-If/ROI Solar y predicción de consumo eléctrico construida con **React + TypeScript**, **Python + FastAPI**, **Pandas / NumPy / Scikit-learn**, **PostgreSQL** y **OpenRouter AI**.

---

## Despliegue en 1 Clic (Enlace Directo para Compartir / Evaluar)

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Andresdev14/datavision-energy)

- **Enlace desplegable (Render Blueprint 1-Click):** `https://render.com/deploy?repo=https://github.com/Andresdev14/datavision-energy`
- Empaqueta **Frontend React + Backend FastAPI + Scikit-learn + Usuario Demo (`andres.montero@datavision.energy` / `DataVision2026!`)** en un solo servicio Docker gratuito mediante [`Dockerfile`](./Dockerfile) y [`render.yaml`](./render.yaml) (también compatible con Railway vía [`railway.json`](./railway.json)).
- **Inteligencia Artificial con OpenRouter:** puedes definir `OPENROUTER_API_KEY` en las variables del despliegue (modelo gratuito por defecto `openrouter/free`), o pegar tu clave directamente en la pantalla **DataVision AI (`/ai`)** y probar la conexión en vivo.

---

## Estado de Desarrollo por Sub-Etapas

| Sub-Etapa | Alcance | Estado |
|---|---|---|
| **D1** | Monorepo, esquema relacional (6 tablas ORM) y autenticación JWT en FastAPI | **Completada** |
| **D2** | Ingesta CSV/Excel, APIs externas (Open-Meteo / Tarifas) y limpieza con Pandas/NumPy | **Completada** |
| **D3** | Motor analítico, Isolation Forest, pronóstico Scikit-learn, módulo IA (LLM) e informes | **Completada** |
| **D4** | Frontend SPA en React + TypeScript (7 pantallas + gráficas Chart.js + Tailwind CSS) | **Completada** |
| **D5** | Pruebas E2E, contenerización Docker/Nginx, seguridad, CI/CD y despliegue (Cloudflare Pages + AWS) | **Completada** |

---

## Endpoints Implementados (D1 + D2 + D3)

### Autenticación (`/api/v1/auth`)
- `POST /api/v1/auth/register` · `POST /api/v1/auth/login` · `POST /api/v1/auth/token`
- `GET /api/v1/auth/me` · `POST /api/v1/auth/recover` · `POST /api/v1/auth/reset-password`

### Importación y Fuentes Externas (`/api/v1/datasets`)
- `POST /api/v1/datasets/upload` · `POST /api/v1/datasets/load-sample`
- `GET /api/v1/datasets/` · `GET /api/v1/datasets/{id}` · `GET /api/v1/datasets/{id}/preview`
- `POST /api/v1/datasets/{id}/sync-external` · `DELETE /api/v1/datasets/{id}`

### Procesamiento y Limpieza (`/api/v1/processing`)
- `GET /api/v1/processing/{id}/profile` · `POST /api/v1/processing/{id}/clean` · `GET /api/v1/processing/{id}/history`

### Analítica, Anomalías y Pronóstico ML (`/api/v1/analytics`)
- `POST /api/v1/analytics/{id}/run` · `GET /api/v1/analytics/{id}/dashboard` (filtros por fecha, sede, zona y tarifa)
- `GET /api/v1/analytics/{id}/anomalies` (*Isolation Forest*) · `GET /api/v1/analytics/{id}/forecast` (*Gradient Boosting*)

### Inteligencia Artificial (`/api/v1/ai`)
- `GET /api/v1/ai/{id}/insights` — Resumen ejecutivo automático y recomendaciones cuantificadas
- `POST /api/v1/ai/{id}/chat` · `GET /api/v1/ai/{id}/conversations` — Consultas en lenguaje natural

### Informes e Historial (`/api/v1/reports`)
- `POST /api/v1/reports/{id}/generate` · `GET /api/v1/reports/` · `GET /api/v1/reports/{report_id}` · `GET /api/v1/reports/{report_id}/download` (PDF, XLSX, CSV, JSON)

---

## Cómo Ejecutar Localmente

### Opción A — Stack Completo con Docker Compose (Recomendada)
```powershell
docker compose up --build -d
```
- Aplicación Frontend SPA (Nginx): **http://localhost:8080**
- Backend API Swagger UI: **http://localhost:8000/docs**
- Base de datos PostgreSQL 16: `localhost:5432`

### Opción B — Ejecución Nativa en Desarrollo

#### 1. Backend (FastAPI + Scikit-learn)
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
Documentación interactiva Swagger UI: **http://127.0.0.1:8000/docs**  
Usuario demo: `andres.montero@datavision.energy` / `DataVision2026!`

#### 2. Frontend (React + TypeScript + Vite)
```powershell
cd frontend
npm install
npm run dev
```
Aplicación web SPA: **http://localhost:5173**

## Despliegue en la Nube y Planificación

- Guía de producción (**Cloudflare Pages + AWS ECS Fargate + RDS PostgreSQL**): [`docs/DEPLOYMENT_CLOUDFLARE_AWS.md`](./docs/DEPLOYMENT_CLOUDFLARE_AWS.md)
- Plantilla AWS ECS Task Definition: [`deploy/aws/ecs-task-definition.json`](./deploy/aws/ecs-task-definition.json)
- Documentación de planificación y arquitectura (Etapas 01–05): carpeta [`docs/`](./docs/)

## Ejecutar Pruebas Automatizadas

```powershell
# Backend (incluye D1-D3 y flujo E2E D5)
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend (typecheck, Vitest + E2E y build de producción)
cd frontend
npm run typecheck
npm test
npm run build
```
