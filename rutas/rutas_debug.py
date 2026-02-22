"""Rutas temporales de depuración (Entregable 3 - FASE 1).

Reglas:
- No romper endpoints existentes.
- Insertar un registro mínimo controlado para verificar:
  engine, sesión, creación de tablas e inserción real.
"""

from __future__ import annotations

from flask import Blueprint, jsonify

from database import crear_tablas, obtener_sesion
from modelos.enums import EstadoTareaEnum, PrioridadEnum
from modelos.task_model import Task
from modelos.user_story_model import UserStory


plano_rutas_debug = Blueprint("rutas_debug", __name__)


@plano_rutas_debug.get("/debug/db-insert-test")
def prueba_insercion_base_datos():
	try:
		crear_tablas()

		with obtener_sesion() as sesion:
			historia_usuario = UserStory(
				project="proyecto_demo",
				role="usuario",
				goal="probar_conexion_mysql",
				reason="validar_fase_2",
				description="Inserción controlada para validar engine/sesión/tablas.",
				priority=PrioridadEnum.media,
				story_points=3,
				effort_hours=2.5,
			)
			tarea = Task(
				title="tarea_demo",
				description="Task de prueba asociada a una UserStory.",
				priority=PrioridadEnum.media,
				effort_hours=1.0,
				status=EstadoTareaEnum.pendiente,
				assigned_to="debug",
				user_story=historia_usuario,
			)
			sesion.add(historia_usuario)
			sesion.add(tarea)
			sesion.commit()
			sesion.refresh(historia_usuario)
			sesion.refresh(tarea)

			conteo_tareas = (
				sesion.query(Task)
				.filter(Task.user_story_id == historia_usuario.id)
				.count()
			)

		return (
			jsonify(
				{
					"estado": "ok",
					"mensaje": "Inserción de prueba (UserStory + Task) realizada correctamente.",
					"user_story_id": historia_usuario.id,
					"task_id": tarea.id,
					"tasks_count": conteo_tareas,
				}
			),
			200,
		)
	except Exception as error:
		return (
			jsonify(
				{
					"estado": "error",
					"mensaje": "Fallo en prueba de inserción MySQL.",
					"detalle": str(error),
					"nota": (
						"Si ya ejecutaste FASE 1, las tablas existentes pueden no tener las nuevas columnas. "
						"Solución (manual y solo en entorno de desarrollo): DROP TABLE tasks; DROP TABLE user_stories; "
						"y vuelve a llamar a este endpoint para recrearlas con Base.metadata.create_all()."
					),
				}
			),
			500,
		)
