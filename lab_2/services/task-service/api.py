from fastapi import Depends, Request
from uuid import UUID
from common.runtime import application, authentication, internal
from common.storage import save
from . import schemas, logic
from .database import engine, session
from .config import settings
from .publisher import lifespan

app = application(
    settings,
    engine,
    dependencies=[settings.project_url, settings.comment_url],
    broker=True,
    lifespan=lifespan,
)
current = authentication(settings)


@app.post("/api/tasks", response_model=schemas.Task, status_code=201)
def create(
    data: schemas.Create, request: Request, user=Depends(current), db=Depends(session)
):
    return logic.create(db, data, user, request)


@app.get("/api/tasks", response_model=list[schemas.Task])
def listing(
    project_id: UUID, request: Request, user=Depends(current), db=Depends(session)
):
    return logic.listing(db, project_id, request)


@app.get("/api/tasks/{id}", response_model=schemas.Task)
def detail(id: UUID, request: Request, user=Depends(current), db=Depends(session)):
    return logic.accessible(db, id, user, request)


@app.patch("/api/tasks/{id}", response_model=schemas.Task)
def update(
    id: UUID,
    data: schemas.Update,
    request: Request,
    user=Depends(current),
    db=Depends(session),
):
    return save(db, logic.accessible(db, id, user, request), data)


@app.delete("/api/tasks/{id}", status_code=204)
def delete(id: UUID, request: Request, user=Depends(current), db=Depends(session)):
    logic.remove(db, id, user, request)


@app.get(
    "/internal/tasks/exists/project/{id}", dependencies=[Depends(internal(settings))]
)
def exists(id: UUID, db=Depends(session)) -> bool:
    return logic.has_children(db, id)
