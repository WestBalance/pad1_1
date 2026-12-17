from sqlalchemy import Column, String, JSON
from common.storage import Record


class Task(Record):
    __tablename__ = "tasks"
    project_id = Column(String, index=True, nullable=False)
    title = Column(String, nullable=False)
    description = Column(String, nullable=False)
    status = Column(String, nullable=False)
    priority = Column(String, nullable=False)


class Outbox(Record):
    __tablename__ = "outbox"
    payload = Column(JSON, nullable=False)
    request_id = Column(String, nullable=False)
