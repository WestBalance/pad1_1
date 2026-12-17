from common.contracts import Input, Output, Title, Description, Patch
from uuid import UUID
from typing import Literal, Annotated
from pydantic import StringConstraints


class Create(Input):
    title: Title
    description: Description = ""


class Update(Patch):
    title: Title | None = None
    description: Description | None = None


class Project(Output):
    title: str
    description: str
    owner_id: UUID
