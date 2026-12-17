from fastapi import Depends
from common.runtime import application, authentication
from . import schemas, logic
from .database import engine, session
from .config import settings

app = application(settings, engine, dependencies=[settings.user_url])


@app.post("/api/auth/register", response_model=schemas.Identity, status_code=201)
def register(data: schemas.Registration, db=Depends(session)):
    return logic.register(db, data)


@app.post("/api/auth/login", response_model=schemas.Token)
def login(data: schemas.Credentials, db=Depends(session)):
    return logic.login(db, data)


@app.get("/api/auth/verify", response_model=schemas.Identity)
def verify(user=Depends(authentication(settings))):
    return {"id": user}
