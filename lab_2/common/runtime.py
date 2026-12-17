import json, logging, re, secrets
from contextvars import ContextVar
from datetime import datetime, timezone
from uuid import uuid4
import httpx, jwt
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.security import HTTPBearer
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

request_id = ContextVar("request_id", default="-")


def logger(cfg):
    def log(message, level="INFO"):
        if logging.getLevelName(level) >= logging.getLevelName(cfg.log_level.upper()):
            print(
                json.dumps(
                    dict(
                        timestamp=datetime.now(timezone.utc).isoformat(),
                        service=cfg.service,
                        level=level,
                        request_id=request_id.get(),
                        message=message,
                    )
                ),
                flush=True,
            )

    return log


def authentication(cfg):
    def current(credentials=Depends(HTTPBearer(auto_error=False))):
        if credentials:
            try:
                return jwt.decode(
                    credentials.credentials,
                    cfg.jwt_secret,
                    algorithms=[cfg.jwt_algorithm],
                    options={"require": ["sub", "exp"]},
                )["sub"]
            except jwt.InvalidTokenError:
                pass
        raise HTTPException(
            401, "Invalid or missing token", headers={"WWW-Authenticate": "Bearer"}
        )

    return current


def internal(cfg):
    def check(request: Request):
        if not cfg.internal_secret or not secrets.compare_digest(
            request.headers.get("x-internal-secret", "").encode(),
            cfg.internal_secret.encode(),
        ):
            raise HTTPException(403, "Internal access only")

    return check


def owner(actual, user):
    if actual != user:
        raise HTTPException(403, "Access denied")


def call(cfg, url, method="GET", request=None, private=False, **kwargs):
    headers = {"X-Request-ID": request_id.get()}
    if private:
        headers["X-Internal-Secret"] = cfg.internal_secret
    elif request:
        headers["Authorization"] = request.headers.get("authorization", "")
    log = logger(cfg)
    try:
        response = httpx.request(
            method,
            url,
            headers=headers,
            timeout=cfg.http_timeout,
            trust_env=False,
            **kwargs,
        )
    except httpx.TimeoutException:
        log("Upstream timeout", "ERROR")
        raise HTTPException(504, "Service timeout")
    except httpx.HTTPError:
        log("Upstream unavailable", "ERROR")
        raise HTTPException(503, "Service unavailable")
    log(f"{method} {httpx.URL(url).host} {response.status_code}")
    if response.is_error:
        raise HTTPException(
            response.status_code, response.json().get("detail", "Upstream error")
        )
    return response


def application(cfg, engine=None, broker=False, dependencies=(), **options):
    app = FastAPI(title="TaskFlow • " + cfg.service, **options)
    log = logger(cfg)
    if engine is not None:
        from .storage import Base

        Base.metadata.create_all(engine)

    @app.middleware("http")
    async def trace(request, call_next):
        rid = request.headers.get("x-request-id", "")
        request_id.set(
            rid if re.fullmatch(r"[\w.-]{1,100}", rid, re.ASCII) else str(uuid4())
        )
        log("Incoming " + request.method)
        try:
            response = await call_next(request)
        except Exception as exc:
            log(type(exc).__name__, "ERROR")
            response = JSONResponse({"detail": "Internal error"}, 500)
        route = getattr(request.scope.get("route"), "path", "unknown")
        log(
            f"{request.method} {route} {response.status_code}",
            "ERROR" if response.status_code >= 500 else "INFO",
        )
        response.headers["X-Request-ID"] = request_id.get()
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(request, error):
        return JSONResponse(
            {
                "detail": "Invalid request data",
                "fields": [list(e["loc"]) for e in error.errors()],
            },
            422,
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request, error):
        log(type(error).__name__, "ERROR")
        if isinstance(error, IntegrityError):
            return JSONResponse({"detail": "Data conflict"}, 409)
        return JSONResponse({"detail": "Database error"}, 500)

    @app.get("/health", tags=["system"])
    def health():
        return {"status": "ok"}

    @app.get("/ready", tags=["system"])
    def ready():
        try:
            if engine is not None:
                with engine.connect() as connection:
                    connection.execute(text("SELECT count(*) FROM sqlite_master"))
            if broker:
                from .events import connect

                connect(cfg).close()
            for url in dependencies if cfg.check_http_dependencies else ():
                call(cfg, url + ("/ready" if engine is None else "/health"))
        except Exception as exc:
            log(type(exc).__name__, "ERROR")
            raise HTTPException(503, "Dependency unavailable")
        return {"status": "ready"}

    return app
