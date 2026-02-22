"""Schemas Pydantic para UserStory (Entregable 3 - FASE 2)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from modelos.enums import PrioridadEnum


class UserStoryCreateSchema(BaseModel):
	project: str
	role: str
	goal: str
	reason: str
	description: str
	priority: PrioridadEnum
	story_points: int = Field(ge=1, le=8)
	effort_hours: float = Field(gt=0)

	model_config = {"from_attributes": True}


class UserStorySchema(UserStoryCreateSchema):
	id: int
	created_at: object


class UserStoryListSchema(BaseModel):
	user_stories: list[UserStorySchema]

	model_config = {"from_attributes": True}
