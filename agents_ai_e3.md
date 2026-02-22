# agents_ai_e3.md
# Programa Avanzado en Inteligencia Artificial para Programar
# Proyecto: Generación de tareas a partir de historias de usuario
# Entregable 3
# Autor: Guillermo Ramírez Villanueva
# Desarrollo incremental obligatorio

---

# 1. JERARQUÍA DE DOCUMENTOS

Este documento depende de:

- agents_core.md  → reglas base de arquitectura y desarrollo
- agents_ai_e2.md    → reglas de IA estructurada y modularidad

Si existe contradicción:
agents_ai_core.md > agents_ai_a2.md > agents_ai_e3.md

---

# 2. OBJETIVO DEL ENTREGABLE 3

Transformar el sistema actual en una aplicación completa con:

✔ Persistencia en MySQL  
✔ Modelos SQLAlchemy  
✔ Schemas Pydantic  
✔ Endpoints MVC reales  
✔ Interfaz Jinja con Bootstrap  
✔ Generación estructurada de IA  
✔ Relación many-to-one UserStory → Task  

---

# 3. ARQUITECTURA OBLIGATORIA

Estructura del proyecto:

/app
    /models
        user_story_model.py
        task_model.py
    /schemas
        user_story_schema.py
        task_schema.py
    /services
        ia_service.py
        user_story_service.py
        task_service.py
    /routes
        user_story_routes.py
    /templates
        base.html
        user_stories.html
        tasks.html
    config.py
    database.py
    main.py

No mezclar capas.
No colocar lógica de IA dentro de routes.
No colocar SQL en templates.

---

# 4. GESTIÓN DE CREDENCIALES (OBLIGATORIO)

NO usar variables de entorno.

NO hardcodear credenciales.

Se debe implementar el siguiente patrón:

## 4.1 Archivo real (NO versionado)

secrets.local.json

Este archivo contiene:

- Credenciales MySQL
- API Keys
- Otros secretos

Debe agregarse a .gitignore.

Ejemplo:

{
  "mysql": {
    "host": "localhost",
    "port": 3306,
    "database": "proyecto_ia",
    "user": "root",
    "password": "TU_PASSWORD_AQUI"
  },
  "openai": {
    "api_key": "TU_API_KEY_AQUI"
  }
}

---

## 4.2 Archivo plantilla (SÍ versionado)

secrets.template.json

Contiene estructura sin credenciales reales.

Sirve para que el usuario copie y cree:

secrets.local.json

---

## 4.3 .gitignore obligatorio

Debe incluir:

secrets.local.json
config/secrets.local.json

---

## 4.4 Carga centralizada en config.py

config.py será el único punto donde se leen secretos.

Debe:

- Validar existencia del archivo
- Lanzar error claro si no existe
- Construir DATABASE_URL dinámicamente
- Exponer OPENAI_API_KEY

Ningún otro archivo debe acceder directamente al JSON.

---

# 5. BASE DE DATOS – MYSQL

Motor: MySQL

Ejecución local recomendada (proyecto): MySQL en contenedor Docker.

Objetivo:
- Evitar instalaciones locales.
- Mantener un entorno reproducible.

Ejemplo (sin credenciales reales):

docker run --name mysql-e3 \
  -e MYSQL_ROOT_PASSWORD=TU_PASSWORD_AQUI \
  -e MYSQL_DATABASE=proyecto_ia \
  -p 3306:3306 \
  -v mysql_e3_data:/var/lib/mysql \
  -d mysql:8.0

Notas:
- Para detener: docker stop mysql-e3
- Para iniciar: docker start mysql-e3
- No incluir nunca contraseñas reales en commits.

Obligatorio:

- SQLAlchemy ORM
- DeclarativeBase
- relationship()
- ForeignKey()
- server_default=func.now()

No usar consultas SQL crudas salvo necesidad justificada.

---

# 6. MODELOS SQLALCHEMY

## 6.1 UserStory

Campos:

id → primary_key  
project → String  
role → String  
goal → String  
reason → String  
description → Text  
priority → Enum('baja','media','alta','bloqueante')  
story_points → Integer (1-8)  
effort_hours → Float  
created_at → DateTime server_default  

Relación:
tasks = relationship("Task", back_populates="user_story")

---

## 6.2 Task

id → primary_key  
title → String  
description → Text  
priority → Enum  
effort_hours → Float  
status → Enum('pendiente','en_progreso','en_revision','completada')  
assigned_to → String  
user_story_id → ForeignKey  
created_at → DateTime server_default  

Relación:
user_story = relationship("UserStory", back_populates="tasks")

---

# 7. SCHEMAS PYDANTIC

Separar:

UserStoryCreateSchema  
UserStorySchema  
UserStoryListSchema  

TaskCreateSchema  
TaskSchema  
TaskListSchema  

Debe incluir:

model_config = { "from_attributes": True }

Validaciones obligatorias:

- story_points entre 1 y 8
- effort_hours > 0
- priority válida
- status inicia en "pendiente"

---

# 8. ENDPOINTS MVC

## GET /user-stories

Renderiza user_stories.html

Debe:

- Mostrar formulario prompt
- Mostrar tabla historias existentes
- Botón "Generar tareas"

---

## POST /user-stories

Flujo:

1. Recibir prompt
2. Llamar ia_service.generar_historia()
3. Validar JSON estructurado
4. Persistir
5. Redirigir

---

## POST /user-stories/{id}/generate-tasks

Flujo:

1. Obtener historia
2. Llamar ia_service.generar_tareas()
3. Validar JSON lista
4. Persistir tareas asociadas
5. Redirigir

---

## GET /user-stories/{id}/tasks

Renderiza tasks.html

Debe mostrar:

- Tabla tareas
- Prioridad
- Estado
- Horas estimadas
- Botón volver

---

# 9. SALIDAS ESTRUCTURADAS IA (OBLIGATORIO)

No permitir texto libre.

Historia esperada:

{
  "project": "",
  "role": "",
  "goal": "",
  "reason": "",
  "description": "",
  "priority": "",
  "story_points": 0,
  "effort_hours": 0
}

Tareas esperadas:

[
  {
    "title": "",
    "description": "",
    "priority": "",
    "effort_hours": 0,
    "status": "pendiente",
    "assigned_to": ""
  }
]

Si el JSON es inválido:

- No persistir
- Lanzar error controlado

---

# 10. INTERFAZ DE USUARIO

Framework permitido:

Bootstrap 5 (preferido)

Obligatorio:

- base.html
- Navbar
- Tablas responsivas
- Diseño limpio profesional
- No edición ni borrado

---

# 11. DESARROLLO INCREMENTAL OBLIGATORIO

FASE 1  
Conexión MySQL  
Creación tablas  
Prueba inserción manual  

Nota práctica (FASE 1):
- Se validará la conexión contra el MySQL en Docker.
- Debe confirmarse creación de tablas e inserción real con un endpoint temporal de debug.

FASE 2  
Modelos completos  
Relaciones funcionando  

FASE 3  
Schemas con validaciones  

FASE 4  
GET /user-stories  
Render HTML  

FASE 5  
POST /user-stories con IA  

FASE 6  
POST generate-tasks  

FASE 7  
GET tasks  
UI completa  

No avanzar sin probar la fase anterior.

---

# 12. ERRORES PROHIBIDOS

✘ Hardcodear credenciales  
✘ Subir secrets.local.json  
✘ Mezclar capas  
✘ No validar JSON IA  
✘ No usar relationship  
✘ No usar server_default  

---

# 13. RESULTADO FINAL

El proyecto debe contener:

- Código limpio
- Templates HTML
- requirements.txt
- README.md
- secrets.template.json
- .gitignore correcto
- Sin secretos reales

---

# 14. FILOSOFÍA DEL ENTREGABLE

Este entregable consolida:

Arquitectura real  
Persistencia profesional  
Separación de capas  
IA estructurada  
UI navegable  

Se evalúa:

Modelado  
Persistencia  
Integración IA  
Presentación profesional  
Calidad de arquitectura  

---

FIN DEL DOCUMENTO