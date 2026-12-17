from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import create_engine, Column, String, DateTime, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from fastapi import HTTPException


class Base(DeclarativeBase):
    pass


class Record(Base):
    __abstract__ = True
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    created_at = Column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )


def database(path):
    engine = create_engine(
        "sqlite:///" + path, connect_args={"check_same_thread": False}
    )
    factory = sessionmaker(engine, expire_on_commit=False)

    def session():
        with factory() as db:
            yield db

    return engine, session


def lock(db, exclusive=False):
    db.execute(text("BEGIN EXCLUSIVE" if exclusive else "BEGIN IMMEDIATE"))


def get(db, model, key):
    item = db.get(model, str(key))
    if not item:
        raise HTTPException(404, "Resource not found")
    return item


def save(db, item, patch=None):
    if patch:
        for key, value in patch.model_dump(exclude_unset=True).items():
            setattr(item, key, value)
    db.add(item)
    db.commit()
    return item
