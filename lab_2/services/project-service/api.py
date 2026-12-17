from fastapi import Depends, Request
from uuid import UUID
from common.runtime import application, authentication, internal
from common.storage import save
from . import schemas, logic
from .database import engine, session
from .config import settings

app = application(settings, engine, dependencies=[settings.task_url])
current = authentication(settings)


@app.post("/api/projects", response_model=schemas.Project, status_code=201)
def create(
    data: schemas.Create, request: Request, user=Depends(current), db=Depends(session)
):
    return logic.create(db, data, user, request)


@app.get("/api/projects", response_model=list[schemas.Project])
def listing(request: Request, user=Depends(current), db=Depends(session)):
    return logic.listing(db, user, request)


@app.get("/api/projects/{id}", response_model=schemas.Project)
def detail(id: UUID, request: Request, user=Depends(current), db=Depends(session)):
    return logic.accessible(db, id, user, request)


@app.patch("/api/projects/{id}", response_model=schemas.Project)
def update(
    id: UUID,
    data: schemas.Update,
    request: Request,
    user=Depends(current),
    db=Depends(session),
):
    return save(db, logic.accessible(db, id, user, request), data)


@app.delete("/api/projects/{id}", status_code=204)
def delete(id: UUID, request: Request, user=Depends(current), db=Depends(session)):
    logic.remove(db, id, user, request)
