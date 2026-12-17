from sqlalchemy import Column, Boolean, String
from common.storage import Record


class Notification(Record):
    __tablename__ = "notifications"
    recipient_id = Column(String, index=True, nullable=False)
    text = Column(String, nullable=False)
    is_read = Column(Boolean, default=False)
    task_id = Column(String, nullable=False)
