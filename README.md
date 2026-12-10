# DataVision Energy

Plataforma inteligente de análisis, detección de desperdicios y predicción de consumo eléctrico construida con **React + TypeScript**, **Python + FastAPI**, **Pandas / NumPy / Scikit-learn**, **PostgreSQL** e **IA**.

---

## Estado de Desarrollo por Sub-Etapas

| Sub-Etapa | Alcance | Estado |
|---|---|---|
| **D1** | Monorepo, esquema relacional (6 tablas ORM) y autenticación JWT en FastAPI | **Completada** |
| **D2** | Ingesta CSV/Excel, APIs externas (Open-Meteo / Tarifas) y limpieza con Pandas/NumPy | **Completada** |
| **D3** | Motor analítico, Isolation Forest, pronóstico Scikit-learn, módulo IA (LLM) e informes | **Completada** |
| **D4** | Frontend SPA en React + TypeScript (7 pantallas + gráficas Chart.js + Tailwind CSS) | **Completada** |
| **D5** | Pruebas E2E, CI/CD y despliegue (Cloudflare Pages + AWS) | Pendiente |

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

### 1. Backend (FastAPI + Scikit-learn)
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
Documentación interactiva Swagger UI: **http://127.0.0.1:8000/docs**  
Usuario demo: `andres.montero@datavision.energy` / `DataVision2026!`

### 2. Frontend (React + TypeScript + Vite)
```powershell
cd frontend
npm install
npm run dev
```
Aplicación web SPA: **http://localhost:5173**

## Ejecutar Pruebas Automatizadas

```powershell
# Backend
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend
cd frontend
npm run typecheck
npm test
npm run build
```
