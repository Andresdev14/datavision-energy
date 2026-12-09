# DataVision Energy

Plataforma inteligente de análisis, detección de desperdicios y predicción de consumo eléctrico construida con **React + TypeScript**, **Python + FastAPI**, **Pandas / NumPy / Scikit-learn**, **PostgreSQL** e **IA**.

---

## Estado de Desarrollo por Sub-Etapas

| Sub-Etapa | Alcance | Estado |
|---|---|---|
| **D1** | Monorepo, esquema relacional (6 tablas ORM) y autenticación JWT en FastAPI | **Completada** |
| **D2** | Ingesta CSV/Excel, APIs externas (Open-Meteo / Tarifas) y limpieza con Pandas/NumPy | Pendiente |
| **D3** | Motor analítico, Isolation Forest, pronóstico Scikit-learn, módulo IA (LLM) e informes | Pendiente |
| **D4** | Frontend SPA en React + TypeScript (7 pantallas + gráficas Plotly/Chart.js) | Pendiente |
| **D5** | Pruebas E2E, CI/CD y despliegue (Cloudflare Pages + AWS) | Pendiente |

---

## Arquitectura de Sub-Etapa D1 Implementada

- **Entidades ORM (`backend/app/models/`):** `users`, `datasets`, `cleaning_jobs`, `analysis_results`, `ai_conversations`, `reports`.
- **Seguridad y Autenticación (`backend/app/routes/auth_routes.py`):**
  - `POST /api/v1/auth/register` — Registro con hash `bcrypt` y emisión de JWT (`201 Created`).
  - `POST /api/v1/auth/login` — Inicio de sesión JSON (`200 OK`).
  - `POST /api/v1/auth/token` — Flujo OAuth2 Password Form compatible con Swagger UI (`/docs`).
  - `GET /api/v1/auth/me` — Perfil del usuario autenticado vía Bearer JWT.
  - `POST /api/v1/auth/recover` y `POST /api/v1/auth/reset-password` — Recuperación de contraseña con token temporal de un solo uso.
  - `GET /health` — Verificación de estado del servicio y conexión activa a base de datos.

---

## Cómo Ejecutar el Backend Localmente

### Opción A: Modo local directo (SQLite por defecto en `backend/.env`)
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
Luego abre la documentación interactiva en **http://127.0.0.1:8000/docs**.

### Opción B: Con PostgreSQL 16 (Docker Desktop iniciado)
1. En la raíz del proyecto ejecuta:
   ```powershell
   docker compose up -d db
   ```
2. En `backend/.env`, cambia `DATABASE_URL` a:
   ```env
   DATABASE_URL=postgresql+psycopg://datavision:datavision@localhost:5432/datavision_energy
   ```
3. Inicia FastAPI:
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
   ```

### Credenciales Demo (Desarrollo)
Al iniciar el servidor en modo `development` (`SEED_DEMO_USER=true`), se crea automáticamente el usuario de demostración alineado con el diseño de Figma:
- **Correo:** `andres.montero@datavision.energy`
- **Contraseña:** `DataVision2026!`

---

## Ejecutar Pruebas Automatizadas

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
