# Etapa 04 — Prototipo Interactivo Navegable (Figma)

> **Proyecto:** DataVision Energy  
> **Enlace directo en Figma:** https://www.figma.com/design/NfyLe9zxCoQWyUDoMnLG5i  
> **Flujo configurado:** `Flujo Principal — DataVision Energy` (Página `02 · Pantallas UX/UI & Prototipo`)  
> **Total de conexiones activas:** **50 interacciones `ON_CLICK`** con transición `DISSOLVE` (`200 ms`, `EASE_IN_AND_OUT`)

---

## 1. Recorrido Principal del Usuario (End-to-End)

El prototipo simula la experiencia real completa de un analista o gestor energético desde el acceso hasta la exportación del informe final:

```text
01 · Inicio de sesión
   │  (Clic en "Iniciar sesión →" o "Continuar con Google / SSO")
   ▼
02 · Dashboard principal
   │  (Clic en "+ Importar datos" o en el menú lateral)
   ▼
03 · Importación de datos
   │  (Clic en "Procesar información →" o "Ir a Procesamiento y Limpieza →")
   ▼
04 · Procesamiento de datos
   │  (Clic en "Aplicar limpieza y analizar →" o "Ejecutar →")
   ▼
05 · Análisis y visualización
   │  (Clic en "Consultar interpretación IA →")
   ▼
06 · Inteligencia artificial
   │  (Clic en "Generar informe ejecutivo →")
   ▼
07 · Informes e historial
      (Exportación PDF / Excel·CSV / JSON o retorno al Dashboard / Nuevo análisis)
```

---

## 2. Mapa de Interacciones Conectadas (50 Conexiones)

| Pantalla Origen | Elementos Interactivos Conectados | Destino(s) |
|---|---|---|
| **01 · Inicio de sesión** | Botón `Iniciar sesión →` y botón `Continuar con Google / SSO Corporativo` | `02 · Dashboard principal` |
| **02 · Dashboard principal** | Menú lateral (`Sidebar`: 5 módulos + `Cerrar sesión`) y CTAs (`+ Importar datos`, `Ver análisis completo`, `Ver IA →`, `Exportar informe →`) | Pantallas `01`, `03`, `04`, `05`, `06`, `07` |
| **03 · Importación de datos** | Menú lateral (`Sidebar`: 5 módulos + `Cerrar sesión`) y CTAs (`Procesar información →`, `Ir a Procesamiento y Limpieza →`) | Pantallas `01`, `02`, `04`, `05`, `06`, `07` |
| **04 · Procesamiento de datos** | Menú lateral (`Sidebar`: 5 módulos + `Cerrar sesión`) y CTAs (`Aplicar limpieza y analizar →`, `Ejecutar →`) | Pantallas `01`, `02`, `03`, `05`, `06`, `07` |
| **05 · Análisis y visualización** | Menú lateral (`Sidebar`: 5 módulos + `Cerrar sesión`) y CTA (`Consultar interpretación IA →`) | Pantallas `01`, `02`, `03`, `04`, `06`, `07` |
| **06 · Inteligencia artificial** | Menú lateral (`Sidebar`: 5 módulos + `Cerrar sesión`) y CTA (`Generar informe ejecutivo →`) | Pantallas `01`, `02`, `03`, `04`, `05`, `07` |
| **07 · Informes e historial** | Menú lateral (`Sidebar`: 5 módulos + `Cerrar sesión`) y CTAs (`Volver al Dashboard`, `+ Nuevo análisis (Importar)`) | Pantallas `01`, `02`, `03`, `04`, `05`, `06` |

---

## 3. Cómo Demostrar el Prototipo en Figma

1. Abre el enlace https://www.figma.com/design/NfyLe9zxCoQWyUDoMnLG5i.
2. En el panel izquierdo de páginas, selecciona **`02 · Pantallas UX/UI & Prototipo`**.
3. Haz clic en el botón **Presentar (▶)** en la barra superior derecha (el punto de inicio configurado es `Flujo Principal — DataVision Energy` sobre la pantalla `01 · Inicio de sesión`).
4. Recorre el flujo principal haciendo clic en los botones CTA verdes/violetas o navega libremente entre módulos usando la barra lateral izquierda.
