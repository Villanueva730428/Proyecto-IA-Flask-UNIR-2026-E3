"""Enums oficiales del dominio E3.

Reglas:
- Los valores son definitivos e inmutables.
- Se reutilizan en SQLAlchemy (Enum nativo) y en Pydantic.
"""

from __future__ import annotations

from enum import Enum


class PrioridadEnum(str, Enum):
	baja = "baja"
	media = "media"
	alta = "alta"
	bloqueante = "bloqueante"


class EstadoTareaEnum(str, Enum):
	pendiente = "pendiente"
	en_progreso = "en_progreso"
	en_revision = "en_revision"
	completada = "completada"
