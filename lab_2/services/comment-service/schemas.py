from common.contracts import Input, Output, Title, Description, Patch
from uuid import UUID
from typing import Literal, Annotated
from pydantic import StringConstraints


class Update(Input):
    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=3000)
    ]


class Create(Update):
    task_id: UUID


class Comment(Output):
    text: str
    task_id: UUID
    author_id: UUID
