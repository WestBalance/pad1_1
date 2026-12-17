from common.contracts import Input, Output, Title, Description, Patch
from uuid import UUID
from typing import Literal, Annotated
from pydantic import StringConstraints

Status = Literal["TODO", "IN_PROGRESS", "DONE"]
Priority = Literal["LOW", "MEDIUM", "HIGH"]


class Create(Input):
    title: Title
    description: Description = ""
    project_id: UUID
    status: Status = "TODO"
    priority: Priority = "MEDIUM"


class Update(Patch):
    title: Title | None = None
    description: Description | None = None
    status: Status | None = None
    priority: Priority | None = None


class Task(Output):
    title: str
    description: str
    project_id: UUID
    status: Status
    priority: Priority
