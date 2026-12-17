from sqlalchemy import Column, String, Boolean
from common.storage import Record


class Account(Record):
    __tablename__ = "accounts"
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    active = Column(Boolean, default=False)
