from uuid import UUID
from fastapi import Depends
from common.runtime import application, authentication
from . import logic, schemas
from .config import settings
from .database import engine, session
from .consumer import lifespan

app = application(settings, engine, broker=True, lifespan=lifespan)
current = authentication(settings)


@app.get("/api/notifications", response_model=list[schemas.Notification])
def listing(user=Depends(current), db=Depends(session)):
    return logic.listing(db, user)


@app.patch("/api/notifications/{id}/read", response_model=schemas.Notification)
def read(id: UUID, user=Depends(current), db=Depends(session)):
    return logic.mark_read(db, id, user)
