from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class SessionItemInput(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

    item_type: Literal['exercise', 'free_block']
    exercise_id: int | None = Field(default=None, gt=0)
    title: str = Field(default='', max_length=200)
    description: str = Field(default='', max_length=10000)
    planned_duration_minutes: int | None = Field(default=None, ge=1, le=1440)
    notes: str = Field(default='', max_length=10000)

    @model_validator(mode='after')
    def validate_item(self):
        if self.item_type == 'exercise':
            if self.exercise_id is None:
                raise ValueError('Exercise items require exercise_id.')
            if self.title:
                raise ValueError('Use the existing exercise title, not a custom title.')
        else:
            if self.exercise_id is not None or not self.title:
                raise ValueError('Free blocks require title and must not contain exercise_id.')
            if self.planned_duration_minutes is None:
                raise ValueError('Free blocks require planned_duration_minutes.')
        return self
