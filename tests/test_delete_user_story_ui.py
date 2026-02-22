"""Tests: eliminar UserStory desde UI (endpoint POST delete).

- Debe borrar también sus Tasks asociadas.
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


def _contar_historias(SessionLocal) -> int:
	with SessionLocal() as sesion:
		return len(sesion.execute(select(UserStory)).scalars().all())


def _contar_tasks(SessionLocal, user_story_id: int) -> int:
	with SessionLocal() as sesion:
		return len(
			sesion.execute(select(Task).where(Task.user_story_id == user_story_id)).scalars().all()
		)


def test_eliminar_user_story_borra_tasks(cliente, monkeypatch: pytest.MonkeyPatch, sesion_sqlite):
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
			priority=PrioridadEnum.alta,
			story_points=5,
			effort_hours=10.0,
		)
		sesion.add(h)
		sesion.commit()
		sesion.refresh(h)
		user_story_id = int(h.id)

		sesion.add_all(
			[
				Task(
					title="T1",
					description="D",
					priority=PrioridadEnum.media,
					effort_hours=1.0,
					status=EstadoTareaEnum.pendiente,
					assigned_to="Dev",
					user_story_id=user_story_id,
				),
				Task(
					title="T2",
					description="D",
					priority=PrioridadEnum.baja,
					effort_hours=2.0,
					status=EstadoTareaEnum.pendiente,
					assigned_to="QA",
					user_story_id=user_story_id,
				),
			]
		)
		sesion.commit()

	assert _contar_historias(SessionLocal) == 1
	assert _contar_tasks(SessionLocal, user_story_id) == 2

	r = cliente.post(f"/user-stories/{user_story_id}/delete", follow_redirects=True)
	assert r.status_code == 200
	assert b"Historia eliminada" in r.data
	assert _contar_historias(SessionLocal) == 0
	assert _contar_tasks(SessionLocal, user_story_id) == 0


def test_eliminar_user_story_inexistente_no_crash(cliente, monkeypatch: pytest.MonkeyPatch, sesion_sqlite):
	_sessionlocal, obtener_sesion_sqlite = sesion_sqlite

	import rutas.rutas_user_stories as rutas_user_stories

	monkeypatch.setattr(rutas_user_stories, "obtener_sesion", obtener_sesion_sqlite)

	r = cliente.post("/user-stories/999/delete", follow_redirects=True)
	assert r.status_code == 200
	assert b"no existe" in r.data.lower()
