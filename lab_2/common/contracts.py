from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID
from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
    model_validator,
    field_validator,
)

Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
Description = Annotated[str, StringConstraints(max_length=5000)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Patch(Input):
    @model_validator(mode="after")
    def nonempty(self):
        if not self.model_fields_set or any(
            v is None for v in self.model_dump(exclude_unset=True).values()
        ):
            raise ValueError("Empty update")
        return self


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def utc(cls, value):
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value
