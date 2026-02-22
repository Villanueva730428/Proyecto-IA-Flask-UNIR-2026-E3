"""Tests Entregable 3 - FASE 5 (POST /user-stories).

Reglas:
- No llamar a OpenAI real.
- No requerir MySQL para correr tests: se usa SQLite en memoria.
"""

from __future__ import annotations

from contextlib import contextmanager

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from database import Base
from modelos.task_model import Task  # noqa: F401  (registra tabla en metadata)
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


def _contar_user_stories(SessionLocal) -> int:
	with SessionLocal() as sesion:
		return len(sesion.execute(select(UserStory)).scalars().all())


def test_post_user_stories_prompt_vacio_no_inserta(cliente, monkeypatch: pytest.MonkeyPatch, sesion_sqlite):
	SessionLocal, obtener_sesion_sqlite = sesion_sqlite

	import rutas.rutas_user_stories as rutas_user_stories

	monkeypatch.setattr(rutas_user_stories, "obtener_sesion", obtener_sesion_sqlite)

	r = cliente.post("/user-stories", data={"prompt": "   "}, follow_redirects=True)
	assert r.status_code == 200
	assert b"El prompt es obligatorio" in r.data
	assert _contar_user_stories(SessionLocal) == 0


def test_post_user_stories_json_invalido_flash_no_inserta(cliente, monkeypatch: pytest.MonkeyPatch, sesion_sqlite):
	SessionLocal, obtener_sesion_sqlite = sesion_sqlite

	import rutas.rutas_user_stories as rutas_user_stories

	monkeypatch.setattr(rutas_user_stories, "obtener_sesion", obtener_sesion_sqlite)

	def fake_generar_historia_usuario(_prompt: str):
		# Simula JSON inválido / incompleto (falla Pydantic).
		return {"project": "Demo"}

	monkeypatch.setattr(rutas_user_stories, "generar_historia_usuario", fake_generar_historia_usuario)

	r = cliente.post("/user-stories", data={"prompt": "algo"}, follow_redirects=True)
	assert r.status_code == 200
	assert b"No se pudo crear la historia" in r.data
	assert _contar_user_stories(SessionLocal) == 0


def test_post_user_stories_exito_inserta_y_redirige(cliente, monkeypatch: pytest.MonkeyPatch, sesion_sqlite):
	SessionLocal, obtener_sesion_sqlite = sesion_sqlite

	import rutas.rutas_user_stories as rutas_user_stories

	monkeypatch.setattr(rutas_user_stories, "obtener_sesion", obtener_sesion_sqlite)

	def fake_generar_historia_usuario(_prompt: str):
		return {
			"project": "Proyecto Demo",
			"role": "usuario",
			"goal": "registrarme",
			"reason": "acceder al sistema",
			"description": "Como usuario quiero registrarme para acceder al sistema.",
			"priority": "alta",
			"story_points": 3,
			"effort_hours": 5.0,
		}

	monkeypatch.setattr(rutas_user_stories, "generar_historia_usuario", fake_generar_historia_usuario)

	r = cliente.post("/user-stories", data={"prompt": "crear historia"}, follow_redirects=True)
	assert r.status_code == 200
	assert b"Historia creada" in r.data
	assert b"Proyecto Demo" in r.data
	assert _contar_user_stories(SessionLocal) == 1
