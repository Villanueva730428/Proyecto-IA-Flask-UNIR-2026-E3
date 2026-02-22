"""Tests Entregable 3 - FASE 6 (POST /user-stories/<id>/generate-tasks).

Reglas:
- No llamar a OpenAI real.
- No requerir MySQL para correr tests: se usa SQLite en memoria.
- Estrategia esperada: regeneración por REEMPLAZO (borra tasks existentes y recrea).
"""

from __future__ import annotations

from contextlib import contextmanager

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from database import Base
from modelos.enums import EstadoTareaEnum, PrioridadEnum
from modelos.task_model import Task
from modelos.user_story_model import UserStory


@pytest.fixture()
def sesion_sqlite():
	engine = create_engine("sqlite+pysqlite:///:memory:")
	Base.metadata.create_all(bind=engine)
	SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)

	@contextmanager
	def _obtener_sesion():
		sesion: Session = SessionLocal()
		try:
			yield sesion
		finally:
			sesion.close()

	return SessionLocal, _obtener_sesion


def _crear_historia(SessionLocal) -> int:
	with SessionLocal() as sesion:
		h = UserStory(
			project="Proyecto Demo",
			role="usuario",
			goal="hacer algo",
			reason="valor",
			description="desc",
			priority=PrioridadEnum.alta,
			story_points=3,
			effort_hours=5.0,
		)
		sesion.add(h)
		sesion.commit()
		sesion.refresh(h)
		return int(h.id)


def _contar_tasks(SessionLocal, user_story_id: int) -> int:
	with SessionLocal() as sesion:
		return len(
			sesion.execute(select(Task).where(Task.user_story_id == user_story_id)).scalars().all()
		)


def _titulos_tasks(SessionLocal, user_story_id: int) -> list[str]:
	with SessionLocal() as sesion:
		return [
			t.title
			for t in sesion.execute(select(Task).where(Task.user_story_id == user_story_id)).scalars().all()
		]


def test_generate_tasks_exito_inserta_y_redirige(cliente, monkeypatch: pytest.MonkeyPatch, sesion_sqlite):
	SessionLocal, obtener_sesion_sqlite = sesion_sqlite

	import rutas.rutas_user_stories as rutas_user_stories

	monkeypatch.setattr(rutas_user_stories, "obtener_sesion", obtener_sesion_sqlite)

	user_story_id = _crear_historia(SessionLocal)

	def fake_generar_tareas_para_historia(_historia):
		# Incluye casos para normalización: status inválido y status ausente.
		return [
			{
				"title": "Tarea 1",
				"description": "Desc 1",
				"priority": "media",
				"effort_hours": 2.0,
				"status": "invalido",
				"assigned_to": "Desarrollador Backend",
			},
			{
				"title": "Tarea 2",
				"description": "Desc 2",
				"priority": "baja",
				"effort_hours": 1.0,
				# sin status
				"assigned_to": "QA",
			},
		]

	monkeypatch.setattr(rutas_user_stories, "generar_tareas_para_historia", fake_generar_tareas_para_historia)

	r = cliente.post(f"/user-stories/{user_story_id}/generate-tasks", follow_redirects=True)
	assert r.status_code == 200
	assert b"Tareas generadas y guardadas" in r.data
	assert b"Tarea 1" in r.data
	assert b"Tarea 2" in r.data
	assert _contar_tasks(SessionLocal, user_story_id) == 2


def test_generate_tasks_historia_inexistente_no_crash(cliente, monkeypatch: pytest.MonkeyPatch, sesion_sqlite):
	_sessionlocal, obtener_sesion_sqlite = sesion_sqlite

	import rutas.rutas_user_stories as rutas_user_stories

	monkeypatch.setattr(rutas_user_stories, "obtener_sesion", obtener_sesion_sqlite)

	r = cliente.post("/user-stories/999/generate-tasks", follow_redirects=True)
	assert r.status_code == 200
	assert b"La historia solicitada no existe" in r.data


def test_generate_tasks_respuesta_invalida_no_borra_existentes(cliente, monkeypatch: pytest.MonkeyPatch, sesion_sqlite):
	SessionLocal, obtener_sesion_sqlite = sesion_sqlite

	import rutas.rutas_user_stories as rutas_user_stories

	monkeypatch.setattr(rutas_user_stories, "obtener_sesion", obtener_sesion_sqlite)

	user_story_id = _crear_historia(SessionLocal)

	# Preinsertar una task existente.
	with SessionLocal() as sesion:
		sesion.add(
			Task(
				title="Existente",
				description="Desc",
				priority=PrioridadEnum.baja,
				effort_hours=1.0,
				status=EstadoTareaEnum.pendiente,
				assigned_to="Dev",
				user_story_id=user_story_id,
			)
		)
		sesion.commit()

	def fake_generar_tareas_para_historia(_historia):
		# Falta title/description/etc -> Pydantic debe fallar.
		return [{"project": "x"}]

	monkeypatch.setattr(rutas_user_stories, "generar_tareas_para_historia", fake_generar_tareas_para_historia)

	r = cliente.post(f"/user-stories/{user_story_id}/generate-tasks", follow_redirects=True)
	assert r.status_code == 200
	assert b"No se pudieron generar tareas" in r.data

	# Debe conservar la task existente (no se borra si falla validación).
	assert _contar_tasks(SessionLocal, user_story_id) == 1
	assert _titulos_tasks(SessionLocal, user_story_id) == ["Existente"]


def test_generate_tasks_regeneracion_reemplaza(cliente, monkeypatch: pytest.MonkeyPatch, sesion_sqlite):
	SessionLocal, obtener_sesion_sqlite = sesion_sqlite

	import rutas.rutas_user_stories as rutas_user_stories

	monkeypatch.setattr(rutas_user_stories, "obtener_sesion", obtener_sesion_sqlite)

	user_story_id = _crear_historia(SessionLocal)

	respuestas = [
		[
			{
				"title": "A1",
				"description": "D",
				"priority": "alta",
				"effort_hours": 2.0,
				"status": "pendiente",
				"assigned_to": "Dev",
			},
			{
				"title": "A2",
				"description": "D",
				"priority": "media",
				"effort_hours": 1.0,
				"status": "pendiente",
				"assigned_to": "Dev",
			},
		],
		[
			{
				"title": "B1",
				"description": "D",
				"priority": "baja",
				"effort_hours": 3.0,
				"status": "pendiente",
				"assigned_to": "QA",
			},
		],
	]

	def fake_generar_tareas_para_historia(_historia):
		return respuestas.pop(0)

	monkeypatch.setattr(rutas_user_stories, "generar_tareas_para_historia", fake_generar_tareas_para_historia)

	cliente.post(f"/user-stories/{user_story_id}/generate-tasks", follow_redirects=True)
	assert _contar_tasks(SessionLocal, user_story_id) == 2
	assert sorted(_titulos_tasks(SessionLocal, user_story_id)) == ["A1", "A2"]

	cliente.post(f"/user-stories/{user_story_id}/generate-tasks", follow_redirects=True)
	assert _contar_tasks(SessionLocal, user_story_id) == 1
	assert _titulos_tasks(SessionLocal, user_story_id) == ["B1"]
