from sqlalchemy import Column, String, JSON
from common.storage import Record


class Project(Record):
    __tablename__ = "projects"
    owner_id = Column(String, index=True, nullable=False)
    title = Column(String, nullable=False)
    description = Column(String, nullable=False)
