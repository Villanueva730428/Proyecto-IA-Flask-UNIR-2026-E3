"""Tests: eliminar Task desde UI (endpoint POST delete).

- No llama a OpenAI.
- No requiere MySQL: usa SQLite en memoria.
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


def _contar_tasks(SessionLocal, user_story_id: int) -> int:
	with SessionLocal() as sesion:
		return len(
			sesion.execute(select(Task).where(Task.user_story_id == user_story_id)).scalars().all()
		)


def test_eliminar_task_exito(cliente, monkeypatch: pytest.MonkeyPatch, sesion_sqlite):
	SessionLocal, obtener_sesion_sqlite = sesion_sqlite

	import rutas.rutas_user_stories as rutas_user_stories

	monkeypatch.setattr(rutas_user_stories, "obtener_sesion", obtener_sesion_sqlite)

	with SessionLocal() as sesion:
		h = UserStory(
			project="P",
			role="R",
			goal="G",
			reason="Re",
			description="D",
			priority=PrioridadEnum.media,
			story_points=3,
			effort_hours=2.0,
		)
		sesion.add(h)
		sesion.commit()
		sesion.refresh(h)

		t = Task(
			title="T",
			description="Desc",
			priority=PrioridadEnum.baja,
			effort_hours=1.0,
			status=EstadoTareaEnum.pendiente,
			assigned_to="Dev",
			user_story_id=int(h.id),
		)
		sesion.add(t)
		sesion.commit()
		sesion.refresh(t)

		user_story_id = int(h.id)
		task_id = int(t.id)

	assert _contar_tasks(SessionLocal, user_story_id) == 1

	r = cliente.post(f"/user-stories/{user_story_id}/tasks/{task_id}/delete", follow_redirects=True)
	assert r.status_code == 200
	assert b"Tarea eliminada" in r.data
	assert _contar_tasks(SessionLocal, user_story_id) == 0


def test_eliminar_task_no_pertenece_no_borra(cliente, monkeypatch: pytest.MonkeyPatch, sesion_sqlite):
	SessionLocal, obtener_sesion_sqlite = sesion_sqlite

	import rutas.rutas_user_stories as rutas_user_stories

	monkeypatch.setattr(rutas_user_stories, "obtener_sesion", obtener_sesion_sqlite)

	with SessionLocal() as sesion:
		h1 = UserStory(
			project="P1",
			role="R",
			goal="G",
			reason="Re",
			description="D",
			priority=PrioridadEnum.media,
			story_points=3,
			effort_hours=2.0,
		)
		h2 = UserStory(
			project="P2",
			role="R",
			goal="G",
			reason="Re",
			description="D",
			priority=PrioridadEnum.media,
			story_points=3,
			effort_hours=2.0,
		)
		sesion.add_all([h1, h2])
		sesion.commit()
		sesion.refresh(h1)
		sesion.refresh(h2)

		t = Task(
			title="T",
			description="Desc",
			priority=PrioridadEnum.baja,
			effort_hours=1.0,
			status=EstadoTareaEnum.pendiente,
			assigned_to="Dev",
			user_story_id=int(h1.id),
		)
		sesion.add(t)
		sesion.commit()
		sesion.refresh(t)

		id_historia_incorrecta = int(h2.id)
		id_tarea = int(t.id)

	assert _contar_tasks(SessionLocal, int(h1.id)) == 1
	assert _contar_tasks(SessionLocal, int(h2.id)) == 0

	r = cliente.post(
		f"/user-stories/{id_historia_incorrecta}/tasks/{id_tarea}/delete",
		follow_redirects=True,
	)
	assert r.status_code == 200
	assert b"no existe" in r.data.lower()
	assert _contar_tasks(SessionLocal, int(h1.id)) == 1
