"""Infraestructura de base de datos (Entregable 3 - FASE 1).

Reglas:
- No romper endpoints existentes.
- No hardcodear credenciales.
- Leer configuración desde .env.
- Driver estándar: PyMySQL.

La conexión se inicializa de forma diferida (lazy) para no impedir que la
aplicación Flask arranque si aún no existe configuración de MySQL.
"""

from __future__ import annotations

from contextlib import contextmanager
from functools import lru_cache
from typing import Iterator
from urllib.parse import quote_plus

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker


load_dotenv()

Base = declarative_base()


def _obtener_variable_entorno(nombre: str) -> str:
	valor = __import__("os").getenv(nombre)
	if valor is None or str(valor).strip() == "":
		raise RuntimeError(
			f"Falta la variable de entorno obligatoria '{nombre}'. "
			"Crea un archivo .env basado en .env.example."
		)
	return valor


def obtener_database_url() -> str:
	host = _obtener_variable_entorno("MYSQL_HOST")
	port = _obtener_variable_entorno("MYSQL_PORT")
	database = _obtener_variable_entorno("MYSQL_DATABASE")
	usuario = _obtener_variable_entorno("MYSQL_USER")
	contrasena = _obtener_variable_entorno("MYSQL_PASSWORD")

	usuario_codificado = quote_plus(usuario)
	contrasena_codificada = quote_plus(contrasena)

	return (
		f"mysql+pymysql://{usuario_codificado}:{contrasena_codificada}"
		f"@{host}:{port}/{database}"
	)


@lru_cache(maxsize=1)
def obtener_engine() -> Engine:
	url = obtener_database_url()
	return create_engine(url, pool_pre_ping=True)


@lru_cache(maxsize=1)
def obtener_session_local() -> sessionmaker[Session]:
	engine = obtener_engine()
	return sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


def crear_tablas() -> None:
	# Importación intencional: registra los modelos en Base.metadata
	# antes de ejecutar create_all.
	from modelos.task_model import Task  # noqa: F401
	from modelos.user_story_model import UserStory  # noqa: F401

	engine = obtener_engine()
	Base.metadata.create_all(bind=engine)


@contextmanager
def obtener_sesion() -> Iterator[Session]:
	SessionLocal = obtener_session_local()
	sesion = SessionLocal()
	try:
		yield sesion
	finally:
		sesion.close()
