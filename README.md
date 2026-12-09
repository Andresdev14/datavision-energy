# DataVision Energy

Plataforma inteligente de análisis, detección de desperdicios y predicción de consumo eléctrico construida con **React + TypeScript**, **Python + FastAPI**, **Pandas / NumPy / Scikit-learn**, **PostgreSQL** e **IA**.

---

## Estado de Desarrollo por Sub-Etapas

| Sub-Etapa | Alcance | Estado |
|---|---|---|
| **D1** | Monorepo, esquema relacional (6 tablas ORM) y autenticación JWT en FastAPI | **Completada** |
| **D2** | Ingesta CSV/Excel, APIs externas (Open-Meteo / Tarifas) y limpieza con Pandas/NumPy | **Completada** |
| **D3** | Motor analítico, Isolation Forest, pronóstico Scikit-learn, módulo IA (LLM) e informes | Pendiente |
| **D4** | Frontend SPA en React + TypeScript (7 pantallas + gráficas Plotly/Chart.js) | Pendiente |
| **D5** | Pruebas E2E, CI/CD y despliegue (Cloudflare Pages + AWS) | Pendiente |

---

## Endpoints Implementados (D1 + D2)

### Autenticación (`/api/v1/auth`)
- `POST /api/v1/auth/register` · `POST /api/v1/auth/login` · `POST /api/v1/auth/token` (OAuth2 Swagger)
- `GET /api/v1/auth/me` · `POST /api/v1/auth/recover` · `POST /api/v1/auth/reset-password`

### Importación y Fuentes Externas (`/api/v1/datasets`)
- `POST /api/v1/datasets/upload` — Carga de archivos `.csv` (`,` / `;`, UTF-8/Latin-1) y `.xlsx/.xls`
- `POST /api/v1/datasets/load-sample` — Carga en 1 clic del dataset de muestra `planta_norte_2026_sample.csv`
- `GET /api/v1/datasets/` · `GET /api/v1/datasets/{id}` · `GET /api/v1/datasets/{id}/preview`
- `POST /api/v1/datasets/{id}/sync-external` — Enriquecimiento climático con **Open-Meteo API** y tarifas horarias (`Valle / Llano / Pico`)
- `DELETE /api/v1/datasets/{id}`

### Procesamiento y Limpieza (`/api/v1/processing`)
- `GET /api/v1/processing/{id}/profile` — Diagnóstico de calidad (nulos, duplicados, outliers y estadísticas por variable)
- `POST /api/v1/processing/{id}/clean` — Pipeline idempotente con **Pandas + NumPy** (interpolación, deduplicación, recorte IQR, fechas ISO y variables derivadas)
- `GET /api/v1/processing/{id}/history` — Historial de limpiezas ejecutadas

---

## Cómo Ejecutar Localmente

### Opción A: Modo local directo (SQLite por defecto en `backend/.env`)
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
Abre la documentación interactiva en **http://127.0.0.1:8000/docs**.

### Opción B: Con PostgreSQL 16 (Docker Desktop iniciado)
1. En la raíz del proyecto ejecuta: `docker compose up -d db`
2. En `backend/.env`, usa: `DATABASE_URL=postgresql+psycopg://datavision:datavision@localhost:5432/datavision_energy`
3. Inicia FastAPI: `.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload`

### Credenciales Demo (Desarrollo)
- **Correo:** `andres.montero@datavision.energy`
- **Contraseña:** `DataVision2026!`

---

## Ejecutar Pruebas Automatizadas

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
