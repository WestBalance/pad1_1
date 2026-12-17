from typing import Literal
from uuid import UUID
from common.contracts import Input, Output


class TaskCreated(Input):
    type: Literal["TaskCreated"]
    event_id: UUID
    task_id: UUID
    project_id: UUID
    user_id: UUID
    title: str


class Notification(Output):
    recipient_id: UUID
    text: str
    is_read: bool
    task_id: UUID
