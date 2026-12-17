from fastapi import Depends, Request
from uuid import UUID
from common.runtime import application, authentication, internal
from common.storage import save
from . import schemas, logic
from .database import engine, session
from .config import settings

app = application(settings, engine, dependencies=[settings.task_url])
current = authentication(settings)


@app.post("/api/comments", response_model=schemas.Comment, status_code=201)
def create(
    data: schemas.Create, request: Request, user=Depends(current), db=Depends(session)
):
    return logic.create(db, data, user, request)


@app.get("/api/comments", response_model=list[schemas.Comment])
def listing(
    task_id: UUID, request: Request, user=Depends(current), db=Depends(session)
):
    return logic.listing(db, task_id, request)


@app.patch("/api/comments/{id}", response_model=schemas.Comment)
def update(
    id: UUID,
    data: schemas.Update,
    request: Request,
    user=Depends(current),
    db=Depends(session),
):
    return save(db, logic.accessible(db, id, user, request), data)


@app.delete("/api/comments/{id}", status_code=204)
def delete(id: UUID, request: Request, user=Depends(current), db=Depends(session)):
    logic.remove(db, id, user, request)


@app.get(
    "/internal/comments/exists/task/{id}", dependencies=[Depends(internal(settings))]
)
def exists(id: UUID, db=Depends(session)) -> bool:
    return logic.has_children(db, id)
