"""Modelo ORM mínimo para Entregable 3 (FASE 1).

Nota:
FASE 2:
- Modelo completo con todos los campos requeridos por E3.
- Relación many-to-one: Task pertenece a UserStory.
"""

from __future__ import annotations

from sqlalchemy import (
	Column,
	DateTime,
	Enum as EnumSqlAlchemy,
	Float,
	ForeignKey,
	Integer,
	String,
	Text,
	func,
)
from sqlalchemy.orm import relationship

from database import Base
from modelos.enums import EstadoTareaEnum, PrioridadEnum


class Task(Base):
	__tablename__ = "tasks"

	id = Column(Integer, primary_key=True, autoincrement=True)
	title = Column(String(255), nullable=False)
	description = Column(Text, nullable=False)
	priority = Column(
		EnumSqlAlchemy(PrioridadEnum, name="priority_enum"),
		nullable=False,
	)
	effort_hours = Column(Float, nullable=False)
	status = Column(
		EnumSqlAlchemy(EstadoTareaEnum, name="status_enum"),
		nullable=False,
		server_default=EstadoTareaEnum.pendiente.value,
	)
	assigned_to = Column(String(255), nullable=False)
	user_story_id = Column(Integer, ForeignKey("user_stories.id"), nullable=False)
	created_at = Column(DateTime, nullable=False, server_default=func.now())

	user_story = relationship("UserStory", back_populates="tasks")
