"""Modelo ORM mínimo para Entregable 3 (FASE 1).

Nota:
FASE 2:
- Modelo completo con todos los campos requeridos por E3.
- Relación many-to-one: UserStory -> Task.
"""

from __future__ import annotations

from sqlalchemy import Column, DateTime, Enum as EnumSqlAlchemy, Float, Integer, String, Text, func
from sqlalchemy.orm import relationship

from database import Base
from modelos.enums import PrioridadEnum


class UserStory(Base):
	__tablename__ = "user_stories"

	id = Column(Integer, primary_key=True, autoincrement=True)
	project = Column(String(255), nullable=False)
	role = Column(String(255), nullable=False)
	goal = Column(String(255), nullable=False)
	reason = Column(String(255), nullable=False)
	description = Column(Text, nullable=False)
	priority = Column(
		EnumSqlAlchemy(PrioridadEnum, name="priority_enum"),
		nullable=False,
	)
	story_points = Column(Integer, nullable=False)
	effort_hours = Column(Float, nullable=False)
	created_at = Column(DateTime, nullable=False, server_default=func.now())

	tasks = relationship(
		"Task",
		back_populates="user_story",
		cascade="all, delete-orphan",
	)
