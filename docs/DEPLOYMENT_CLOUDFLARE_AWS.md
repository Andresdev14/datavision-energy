# Guía de Despliegue — DataVision Energy (`v1.0.0`)

Esta guía describe cómo ejecutar toda la plataforma de forma contenerizada en local y cómo desplegarla en **Cloudflare Pages** (Frontend SPA) + **AWS** (Backend FastAPI en ECS Fargate + Amazon RDS PostgreSQL 16).

---

## 1. Despliegue Full-Stack Local con Docker Compose

Requisitos: Docker Desktop / Docker Engine con soporte `docker compose`.

```powershell
# Desde la raíz del repositorio
docker compose up --build -d
```

Servicios levantados automáticamente:
- **Frontend (Nginx + React SPA):** `http://localhost:8080` (redirige `/api/*` y `/health` hacia el backend)
- **Backend (FastAPI + Scikit-learn):** `http://localhost:8000/docs` y `http://localhost:8000/health`
- **Base de datos (PostgreSQL 16):** `localhost:5432` con volumen persistente `postgres_data`

Para detener los servicios conservando datos:

```powershell
docker compose down
```

---

## 2. Frontend SPA en Cloudflare Pages

El directorio `frontend/public/` ya incluye `_redirects` (`/* /index.html 200` para React Router) y `_headers` (cabeceras de seguridad HTTP).

1. Conecta el repositorio en **Cloudflare Pages → Create a project**.
2. Configura los parámetros de compilación:
   - **Root directory:** `frontend`
   - **Build command:** `npm run build`
   - **Build output directory:** `dist`
   - **Node version:** `NODE_VERSION=22`
3. Define la variable de entorno en producción:
   - `VITE_API_BASE_URL=https://api.tudominio-datavision.com` (URL HTTPS del Application Load Balancer en AWS).

---

## 3. Backend FastAPI en AWS (ECR + ECS Fargate + RDS PostgreSQL)

La plantilla lista para parametrizar se encuentra en [`deploy/aws/ecs-task-definition.json`](../deploy/aws/ecs-task-definition.json).

1. **Base de datos (Amazon RDS PostgreSQL 16):**
   - Crea una instancia RDS PostgreSQL 16 en subredes privadas con cifrado en reposo y grupo de seguridad permitiendo puerto `5432` únicamente desde el Security Group de ECS Fargate.
2. **Secretos (AWS Secrets Manager):**
   - Guarda `DATABASE_URL` (`postgresql+psycopg://...`), `JWT_SECRET_KEY` (clave aleatoria de 32+ bytes; el backend rechaza claves de desarrollo cuando `ENVIRONMENT=production`) y `LLM_API_KEY` (opcional para Gemini).
3. **Imagen Docker (Amazon ECR):**
   ```bash
   docker build -t datavision-energy-api:1.0.0 ./backend
   docker tag datavision-energy-api:1.0.0 <ACCOUNT_ID>.dkr.ecr.<AWS_REGION>.amazonaws.com/datavision-energy-api:1.0.0
   docker push <ACCOUNT_ID>.dkr.ecr.<AWS_REGION>.amazonaws.com/datavision-energy-api:1.0.0
   ```
4. **Servicio ECS Fargate + ALB HTTPS:**
   - Registra `deploy/aws/ecs-task-definition.json` y asóciala a un Application Load Balancer con certificado **AWS ACM (TLS/HTTPS)** y health check en `/health`.
   - Configura `FRONTEND_ORIGIN=https://datavision-energy.pages.dev` para restringir CORS exclusivamente a tu dominio productivo.
