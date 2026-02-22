"""Schemas Pydantic para Task (Entregable 3 - FASE 2)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from modelos.enums import EstadoTareaEnum, PrioridadEnum


class TaskCreateSchema(BaseModel):
	title: str
	description: str
	priority: PrioridadEnum
	effort_hours: float = Field(gt=0)
	status: EstadoTareaEnum = Field(default=EstadoTareaEnum.pendiente)
	assigned_to: str
	user_story_id: int | None = None

	model_config = {"from_attributes": True}


class TaskSchema(TaskCreateSchema):
	id: int
	created_at: object
	user_story_id: int


class TaskListSchema(BaseModel):
	tasks: list[TaskSchema]

	model_config = {"from_attributes": True}
