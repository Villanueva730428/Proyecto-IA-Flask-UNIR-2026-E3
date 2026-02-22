import pytest
from pydantic import ValidationError

from schemas.task_schema import TaskCreateSchema
from schemas.user_story_schema import UserStoryCreateSchema


def test_user_story_story_points_debe_estar_entre_1_y_8():
	with pytest.raises(ValidationError):
		UserStoryCreateSchema(
			project="p",
			role="r",
			goal="g",
			reason="rs",
			description="d",
			priority="media",
			story_points=0,
			effort_hours=1.0,
		)

	with pytest.raises(ValidationError):
		UserStoryCreateSchema(
			project="p",
			role="r",
			goal="g",
			reason="rs",
			description="d",
			priority="media",
			story_points=9,
			effort_hours=1.0,
		)


def test_user_story_effort_hours_debe_ser_mayor_a_cero():
	with pytest.raises(ValidationError):
		UserStoryCreateSchema(
			project="p",
			role="r",
			goal="g",
			reason="rs",
			description="d",
			priority="media",
			story_points=3,
			effort_hours=0,
		)


def test_user_story_priority_solo_valores_oficiales():
	with pytest.raises(ValidationError):
		UserStoryCreateSchema(
			project="p",
			role="r",
			goal="g",
			reason="rs",
			description="d",
			priority="urgente",
			story_points=3,
			effort_hours=1.0,
		)


def test_task_effort_hours_debe_ser_mayor_a_cero():
	with pytest.raises(ValidationError):
		TaskCreateSchema(
			title="t",
			description="d",
			priority="media",
			effort_hours=0,
			assigned_to="a",
		)


def test_task_status_default_es_pendiente_si_no_viene():
	tarea = TaskCreateSchema(
		title="t",
		description="d",
		priority="media",
		effort_hours=1.0,
		assigned_to="a",
	)
	assert tarea.status.value == "pendiente"


def test_task_status_solo_valores_oficiales():
	with pytest.raises(ValidationError):
		TaskCreateSchema(
			title="t",
			description="d",
			priority="media",
			effort_hours=1.0,
			status="cancelada",
			assigned_to="a",
		)
