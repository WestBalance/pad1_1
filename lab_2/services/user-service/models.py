from sqlalchemy import Column, String
from common.storage import Record


class Profile(Record):
    __tablename__ = "profiles"
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
