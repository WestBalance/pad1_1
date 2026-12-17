from fastapi import Depends
from common.runtime import application, authentication, internal
from . import schemas, logic
from .database import engine, session
from .config import settings

app = application(settings, engine)
current = authentication(settings)


@app.post(
    "/internal/users",
    dependencies=[Depends(internal(settings))],
    response_model=schemas.Profile,
)
def create(data: schemas.Create, db=Depends(session)):
    return logic.create(db, data)


@app.get("/api/users/me", response_model=schemas.Profile)
def profile(user=Depends(current), db=Depends(session)):
    return logic.profile(db, user)


@app.patch("/api/users/me", response_model=schemas.Profile)
def rename(data: schemas.Rename, user=Depends(current), db=Depends(session)):
    return logic.profile(db, user, data)
