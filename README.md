# Proyecto – Entregable 3 (continuación de E1 y E2)

Aplicación en **Python 3.12** y **Flask** que evoluciona de forma incremental:

- **Entregable 1 (E1)**: API REST CRUD de tareas con persistencia en **JSON**.
- **Entregable 2 (E2)**: endpoints **/ai/*** integrados con **OpenAI** para enriquecer tareas (sin romper el CRUD).
- **Entregable 3 (E3)**: aplicación completa con **MySQL + SQLAlchemy**, **Pydantic**, **UI Jinja + Bootstrap** y generación estructurada (JSON estricto) de **Historias de Usuario** y **Tareas** mediante **OpenAI**.

---

## Funcionalidades principales

### E1 – CRUD de tareas (persistencia JSON)
- Crear, leer, actualizar y eliminar tareas.
- Persistencia en [datos/tareas.json](datos/tareas.json).
- Endpoints en [rutas/rutas_tareas.py](rutas/rutas_tareas.py).

### E2 – Extensión de IA (OpenAI) sobre tareas
Endpoints bajo `/ai/*` (Blueprint en [rutas/rutas_ai.py](rutas/rutas_ai.py)):
- `POST /ai/tareas/describe`: completa `descripcion`.
- `POST /ai/tareas/categorize`: completa `categoria` (catálogo controlado).
- `POST /ai/tareas/estimate`: estima `horas_estimadas` y se parsea a número.
- `POST /ai/tareas/audit`: genera `analisis_riesgo` + `mitigacion_riesgo` en **dos llamadas**.

La lógica de IA está aislada en [servicios/servicio_ia.py](servicios/servicio_ia.py) usando el **SDK oficial de OpenAI**.

### E3 – UI + MySQL + IA estructurada (UserStory → Task)
UI (Jinja + Bootstrap):
- `GET /user-stories`: lista historias, muestra formulario de prompt.
- `GET /user-stories/<id>/tasks`: lista tasks asociadas.

Acciones:
- `POST /user-stories`: *prompt → OpenAI → JSON estricto → Pydantic → MySQL*.
- `POST /user-stories/<id>/generate-tasks`: *OpenAI → lista JSON estricta → Pydantic (todo o nada) → MySQL*.
- Regeneración anti-duplicados: **REEMPLAZO** (borra tasks previas de la historia e inserta las nuevas).

Persistencia:
- Modelos ORM: [modelos/user_story_model.py](modelos/user_story_model.py) y [modelos/task_model.py](modelos/task_model.py).
- Sesiones SQLAlchemy: [database.py](database.py).

---

## Arquitectura

Estructura en capas (sin lógica SQL en templates y sin IA en rutas):

- **Aplicación (factory)**: [app.py](app.py)
  - Crea Flask y registra Blueprints.
- **Rutas (Flask Blueprints)**: carpeta [rutas/](rutas/)
  - CRUD JSON (`/tareas`)
  - IA (`/ai/*`)
  - MVC/UI E3 (`/user-stories`)
- **Servicios**: carpeta [servicios/](servicios/)
  - Persistencia JSON (E1) y capa IA (OpenAI).
- **Modelos**: carpeta [modelos/](modelos/)
  - Modelo de dominio (E1) y modelos ORM (E3).
- **Schemas (Pydantic)**: carpeta [schemas/](schemas/)
  - Validación estricta de historias y tareas (rangos, enums, defaults).
- **Templates (Jinja2)**: carpeta [templates/](templates/)
  - `base.html`, `user_stories.html`, `tasks.html`.

Flujo E3 (resumen):
1) Formulario UI → `POST /user-stories`
2) [servicios/servicio_ia.py](servicios/servicio_ia.py) consulta OpenAI y exige **JSON estricto**
3) Validación con Pydantic (si falla: no persiste)
4) Persistencia en MySQL con SQLAlchemy
5) Redirect + mensajes flash

---

## Tecnologías y herramientas usadas

- **Python 3.12**
- **Flask** (Blueprints, Jinja2, sesiones/flashes)
- **Bootstrap 5** (UI limpia y responsiva)
- **MySQL 8** (recomendado en Docker)
- **SQLAlchemy ORM** + **PyMySQL** (conexión y modelos)
- **Pydantic v2** (schemas y validación)
- **python-dotenv** (carga de `.env`)
- **OpenAI SDK oficial** (`openai`) para E2/E3
- **pytest** (pruebas unitarias y de endpoints)
- **Postman** (evidencias en `documentos/imagenes_postman/`)
- **Docker / Docker Desktop** (MySQL en contenedor)

---

## Configuración (OpenAI + MySQL)

Este proyecto usa variables de entorno cargadas desde `.env`.

- Plantilla: [.env.example](.env.example)
- Variables:
  - `OPENAI_API_KEY`, `OPENAI_MODEL`
  - `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`

> Importante: `.env` no se versiona.

---

## Ejecución rápida (desarrollo)

### 1) Crear y activar entorno virtual

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 2) Instalar dependencias

```powershell
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### 3) Levantar MySQL (Docker)

Ejemplo:

```powershell
docker run --name mysql-e3 -e MYSQL_ROOT_PASSWORD=TU_PASSWORD_AQUI -e MYSQL_DATABASE=proyecto_ia -p 3306:3306 -d mysql:8.0
```

### 4) Configurar `.env`

Copia `.env.example` como `.env` y completa credenciales.

### 5) Ejecutar la app

```powershell
python app.py
```

- UI E3: `http://127.0.0.1:5000/user-stories`
- Healthcheck: `http://127.0.0.1:5000/`

### (Opcional) Verificación de DB (FASE 1)

Endpoint de debug para crear tablas e insertar un registro controlado:

- `GET /debug/db-insert-test` (ver [rutas/rutas_debug.py](rutas/rutas_debug.py))

---

## Pruebas unitarias

Las pruebas están en [tests/](tests/). Incluyen:
- No regresión para endpoints existentes (`/tareas` y `/ai/*`).
- Validación de schemas Pydantic (rangos/enums/defaults).
- Flujos E3 (crear historia, generar tareas, regeneración por reemplazo, borrados en UI).

Ejecución:

```powershell
pytest -q
```

---

## IA (OpenAI): explicación breve

### E2 – IA para enriquecer tareas
La IA se usa para **completar campos específicos** (descripción, categoría, estimación, auditoría de riesgo). Se aplican reglas como:
- Si el campo ya está completo, el endpoint retorna la tarea sin cambios.
- Para estimación, se parsea el **primer número** a `float`.

### E3 – IA estructurada (JSON estricto)
Para E3 se obliga a que la IA devuelva **solo JSON**, y además se implementa un parseo defensivo para rescatar el JSON si llega texto extra.

Formato esperado (UserStory):
```json
{
  "project": "",
  "role": "",
  "goal": "",
  "reason": "",
  "description": "",
  "priority": "media",
  "story_points": 3,
  "effort_hours": 2.5
}
```

Formato esperado (Tasks):
```json
[
  {
    "title": "",
    "description": "",
    "priority": "media",
    "effort_hours": 1.5,
    "status": "pendiente",
    "assigned_to": ""
  }
]
```

---

## Fragmentos de código (extractos)

### Factory + registro de Blueprints

```python
from flask import Flask
from rutas.rutas_tareas import plano_rutas_tareas
from rutas.rutas_ai import plano_rutas_ai
from rutas.rutas_user_stories import plano_rutas_user_stories

def crear_aplicacion() -> Flask:
    app = Flask(__name__)
    app.register_blueprint(plano_rutas_tareas)
    app.register_blueprint(plano_rutas_ai)
    app.register_blueprint(plano_rutas_user_stories)
    return app
```

### E3: creación de historia (prompt → IA → Pydantic → MySQL)

```python
from schemas.user_story_schema import UserStoryCreateSchema
from servicios.servicio_ia import generar_historia_usuario

datos = generar_historia_usuario(prompt)
historia = UserStoryCreateSchema.model_validate(datos)
# ... persistir con SQLAlchemy
```

### IA estructurada: exigir JSON estricto

```python
def generar_historia_usuario(prompt: str) -> dict:
    texto_sistema = (
        "Devuelve EXCLUSIVAMENTE un único objeto JSON válido "
        "con claves: project, role, goal, reason, description, priority, story_points, effort_hours"
    )
    respuesta = _consultar_openai(texto_sistema, prompt)
    return _extraer_objeto_json(respuesta)
```

---

## Evidencias (imágenes)

### Capturas del Entregable 3 (UI + MySQL + IA)
Carpeta: [documentos/Imagenes_E3/](documentos/Imagenes_E3/)

- **UI general del E3** (pantalla principal):
  - ![UI E3](documentos/Imagenes_E3/UI_E3.jpg)
- **Crear nueva historia de usuario** (formulario / prompt):
  - ![Nueva historia](documentos/Imagenes_E3/NuevaHistoriaDeUsuario.jpg)
- **Generación de historia con IA (OpenAI)**:
  - ![Generación historia](documentos/Imagenes_E3/generacion_deHistoria_conIA.jpg)
- **Tabla/listado de historias (`/user-stories`)**:
  - ![Tabla historias](documentos/Imagenes_E3/Tabla_user_stories.jpg)
- **Generación de tareas desde historia**:
  - ![Generación tareas](documentos/Imagenes_E3/GeneracionDeTareas.jpg)
- **MySQL en Docker Desktop** (entorno de base de datos):
  - ![MySQL Docker Desktop](documentos/Imagenes_E3/MySQL_DockerDesktop.jpg)
- **Vista de base de datos / contenedor**:
  - ![Base de datos Docker](documentos/Imagenes_E3/Base_Datos_Imagen_Docker.jpg)

### Capturas Postman (E1 CRUD)
Carpeta: [documentos/imagenes_postman/](documentos/imagenes_postman/)

- `GET /tareas`: ![GET tareas](documentos/imagenes_postman/leer_tareas_get.png)
- `POST /tareas`: ![POST tareas](documentos/imagenes_postman/crear_tarea_post.png)
- `PUT /tareas/<id>`: ![PUT tareas](documentos/imagenes_postman/actualizar_tarea_put.png)
- `DELETE /tareas/<id>`: ![DELETE tareas](documentos/imagenes_postman/eliminar_tarea_delete.png)

---

## Etapas de construcción (resumen)

- **E1**: API CRUD + persistencia en JSON.
- **E2**: Extensión IA (`/ai/*`) con OpenAI, manteniendo compatibilidad con el CRUD.
- **E3 (incremental)**:
  - **FASE 1**: conexión MySQL + creación de tablas + inserción de prueba.
  - **FASE 2**: modelos ORM + relaciones.
  - **FASE 3**: schemas Pydantic + validaciones.
  - **FASE 4**: UI GET (listado de historias).
  - **FASE 5**: POST crear historia con IA.
  - **FASE 6**: POST generar tareas con IA (lista JSON).
  - **FASE 7**: UI completa (vista tasks y navegación).

---

## Documentos guía

- [agents_core.md](agents_core.md)
- [agents_ai_e2.md](agents_ai_e2.md)
- [agents_ai_e3.md](agents_ai_e3.md)
