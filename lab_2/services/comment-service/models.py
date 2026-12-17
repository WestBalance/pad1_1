from sqlalchemy import Column, String, JSON
from common.storage import Record


class Comment(Record):
    __tablename__ = "comments"
    task_id = Column(String, index=True, nullable=False)
    author_id = Column(String, nullable=False)
    text = Column(String, nullable=False)
