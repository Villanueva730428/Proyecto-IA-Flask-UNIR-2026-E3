"""Rutas web (Jinja) para Entregable 3.

Incluye:
- FASE 4: vistas GET (UI).
- FASE 5: POST /user-stories.
- FASE 6: POST /user-stories/<id>/generate-tasks.

Reglas:
- No romper endpoints existentes.
- Consultar MySQL vía SQLAlchemy.
"""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from database import obtener_sesion
from modelos.task_model import Task
from modelos.user_story_model import UserStory
from modelos.enums import EstadoTareaEnum
from schemas.task_schema import TaskCreateSchema
from schemas.user_story_schema import UserStoryCreateSchema
from servicios.servicio_ia import generar_historia_usuario, generar_tareas_para_historia


def _normalizar_status_tarea_payload(payload: dict) -> dict:
	valor = payload.get("status", None)
	if valor is None:
		return payload
	if isinstance(valor, EstadoTareaEnum):
		return payload
	if isinstance(valor, str):
		texto = valor.strip()
		if texto == "":
			payload.pop("status", None)
			return payload
		permitidos = {e.value for e in EstadoTareaEnum}
		if texto not in permitidos:
			payload["status"] = EstadoTareaEnum.pendiente.value
		else:
			payload["status"] = texto
		return payload
	return payload


plano_rutas_user_stories = Blueprint("rutas_user_stories", __name__)


@plano_rutas_user_stories.get("/user-stories")
def mostrar_user_stories():
	mensaje_error = None
	lista_historias: list[UserStory] = []

	try:
		with obtener_sesion() as sesion:
			lista_historias = (
				sesion.query(UserStory)
				.order_by(UserStory.created_at.desc())
				.all()
			)
	except Exception as error:
		# La UI no debe tumbar la aplicación si MySQL no está accesible.
		mensaje_error = str(error)

	return render_template(
		"user_stories.html",
		user_stories=lista_historias,
		db_error=mensaje_error,
	)


@plano_rutas_user_stories.post("/user-stories")
def crear_user_story():
	prompt = request.form.get("prompt", "")
	prompt_normalizado = (prompt or "").strip()
	if prompt_normalizado == "":
		flash("El prompt es obligatorio.", "danger")
		return redirect(url_for("rutas_user_stories.mostrar_user_stories"))

	try:
		datos_historia = generar_historia_usuario(prompt_normalizado)
		historia_validada = UserStoryCreateSchema.model_validate(datos_historia)
		with obtener_sesion() as sesion:
			nueva_historia = UserStory(
				project=historia_validada.project,
				role=historia_validada.role,
				goal=historia_validada.goal,
				reason=historia_validada.reason,
				description=historia_validada.description,
				priority=historia_validada.priority,
				story_points=historia_validada.story_points,
				effort_hours=historia_validada.effort_hours,
			)
			sesion.add(nueva_historia)
			sesion.commit()
			sesion.refresh(nueva_historia)
		flash(f"Historia creada (#{nueva_historia.id}).", "success")
		return redirect(url_for("rutas_user_stories.mostrar_user_stories"))
	except Exception as error:
		# Error controlado: no persistir y mantener la app estable.
		flash(f"No se pudo crear la historia: {str(error)}", "danger")
		return redirect(url_for("rutas_user_stories.mostrar_user_stories"))


@plano_rutas_user_stories.post("/user-stories/<int:user_story_id>/delete")
def eliminar_user_story(user_story_id: int):
	"""Elimina una UserStory y sus Tasks asociadas.

	- Refleja la acción en DB.
	- Borra primero las tasks asociadas (reemplazo simple, sin depender de ON DELETE).
	"""
	try:
		with obtener_sesion() as sesion:
			historia = sesion.get(UserStory, user_story_id)
			if historia is None:
				flash("La historia solicitada no existe.", "danger")
				return redirect(url_for("rutas_user_stories.mostrar_user_stories"))

			# Borrado en cascada explícito para no depender de FK ON DELETE.
			sesion.query(Task).filter(Task.user_story_id == user_story_id).delete(
				synchronize_session=False
			)
			sesion.delete(historia)
			sesion.commit()

		flash("Historia eliminada.", "success")
		return redirect(url_for("rutas_user_stories.mostrar_user_stories"))
	except Exception as error:
		flash(f"No se pudo eliminar la historia: {str(error)}", "danger")
		return redirect(url_for("rutas_user_stories.mostrar_user_stories"))


@plano_rutas_user_stories.post("/user-stories/<int:user_story_id>/generate-tasks")
def generar_tasks_para_user_story(user_story_id: int):
	"""Genera tareas para una historia y las persiste.

	Estrategia de regeneración (requerida por FASE 6):
	- REEMPLAZO: se borran solo las Tasks asociadas a la historia y se insertan
	  las nuevas (más simple para el entregable).
	- Se valida toda la lista antes de tocar la DB (todo o nada).
	"""
	try:
		# 1) Obtener historia.
		with obtener_sesion() as sesion:
			historia = sesion.get(UserStory, user_story_id)
			if historia is None:
				flash("La historia solicitada no existe.", "danger")
				return redirect(url_for("rutas_user_stories.mostrar_user_stories"))

			# Acceder a campos para evitar lazy-load tras cerrar sesión.
			_ = (
				historia.project,
				historia.role,
				historia.goal,
				historia.reason,
				historia.description,
				historia.priority,
				historia.story_points,
				historia.effort_hours,
			)

		# 2) IA: generar lista de dicts.
		lista_tareas = generar_tareas_para_historia(historia)
		if not isinstance(lista_tareas, list) or len(lista_tareas) == 0:
			raise ValueError("La IA no devolvió una lista de tareas válida")

		# 3) Validación Pydantic (todo o nada) antes de persistir.
		tareas_validadas: list[TaskCreateSchema] = []
		for item in lista_tareas:
			if not isinstance(item, dict):
				raise ValueError("La IA devolvió una tarea con formato inválido")
			# user_story_id se fuerza en persistencia
			item_sin_id = dict(item)
			item_sin_id.pop("user_story_id", None)
			item_sin_id = _normalizar_status_tarea_payload(item_sin_id)
			tareas_validadas.append(TaskCreateSchema.model_validate(item_sin_id))

		# 4) Persistencia (reemplazo).
		with obtener_sesion() as sesion:
			historia_db = sesion.get(UserStory, user_story_id)
			if historia_db is None:
				flash("La historia solicitada no existe.", "danger")
				return redirect(url_for("rutas_user_stories.mostrar_user_stories"))

			# Reemplazo: borrar tareas existentes de esta historia.
			sesion.query(Task).filter(Task.user_story_id == user_story_id).delete(
				synchronize_session=False
			)

			nuevas_tareas: list[Task] = []
			for tarea_schema in tareas_validadas:
				nuevas_tareas.append(
					Task(
						title=tarea_schema.title,
						description=tarea_schema.description,
						priority=tarea_schema.priority,
						effort_hours=tarea_schema.effort_hours,
						status=tarea_schema.status,
						assigned_to=tarea_schema.assigned_to,
						user_story_id=user_story_id,
					)
				)

			sesion.add_all(nuevas_tareas)
			sesion.commit()

		flash("Tareas generadas y guardadas.", "success")
		return redirect(
			url_for(
				"rutas_user_stories.mostrar_tasks_de_user_story",
				user_story_id=user_story_id,
			)
		)
	except Exception as error:
		flash(f"No se pudieron generar tareas: {str(error)}", "danger")
		return redirect(url_for("rutas_user_stories.mostrar_user_stories"))


@plano_rutas_user_stories.get("/user-stories/<int:user_story_id>/tasks")
def mostrar_tasks_de_user_story(user_story_id: int):
	mensaje_error = None
	historia: UserStory | None = None
	lista_tareas: list[Task] = []

	try:
		with obtener_sesion() as sesion:
			historia = sesion.get(UserStory, user_story_id)
			if historia is None:
				return (
					render_template(
						"tasks.html",
						user_story=None,
						tasks=[],
						not_found=True,
					),
					404,
				)

			# Forzar carga de tareas antes de cerrar la sesión.
			lista_tareas = list(historia.tasks)
	except Exception as error:
		mensaje_error = str(error)
		return (
			render_template(
				"tasks.html",
				user_story=historia,
				tasks=lista_tareas,
				db_error=mensaje_error,
			),
			500,
		)

	return render_template(
		"tasks.html",
		user_story=historia,
		tasks=lista_tareas,
	)


@plano_rutas_user_stories.post("/user-stories/<int:user_story_id>/tasks/<int:task_id>/delete")
def eliminar_task_de_user_story(user_story_id: int, task_id: int):
	"""Elimina una Task asociada a una UserStory.

	- Refleja la eliminación en DB.
	- Valida que la historia exista y que la tarea pertenezca a esa historia.
	"""
	try:
		with obtener_sesion() as sesion:
			historia = sesion.get(UserStory, user_story_id)
			if historia is None:
				flash("La historia solicitada no existe.", "danger")
				return redirect(url_for("rutas_user_stories.mostrar_user_stories"))

			tarea = sesion.get(Task, task_id)
			if tarea is None or tarea.user_story_id != user_story_id:
				flash("La tarea solicitada no existe para esta historia.", "danger")
				return redirect(
					url_for(
						"rutas_user_stories.mostrar_tasks_de_user_story",
						user_story_id=user_story_id,
					)
				)

			sesion.delete(tarea)
			sesion.commit()

		flash("Tarea eliminada.", "success")
		return redirect(
			url_for(
				"rutas_user_stories.mostrar_tasks_de_user_story",
				user_story_id=user_story_id,
			)
		)
	except Exception as error:
		flash(f"No se pudo eliminar la tarea: {str(error)}", "danger")
		return redirect(
			url_for(
				"rutas_user_stories.mostrar_tasks_de_user_story",
				user_story_id=user_story_id,
			)
		)
