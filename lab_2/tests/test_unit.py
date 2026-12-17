from types import SimpleNamespace
import pytest, httpx, jwt
from fastapi import HTTPException
from common.runtime import authentication, call
from common.settings import Settings

cfg = Settings(service="tests", port=9000, jwt_secret="a" * 32)


@pytest.mark.parametrize(
    "error,status", [(httpx.ReadTimeout, 504), (httpx.ConnectError, 503)]
)
def test_http_error(monkeypatch, error, status):
    def fail(*args, **kwargs):
        raise error("unavailable")

    monkeypatch.setattr(httpx, "request", fail)
    with pytest.raises(HTTPException) as caught:
        call(cfg, "http://service")
    assert caught.value.status_code == status


def test_expired():
    token = jwt.encode(
        {"sub": "1", "exp": 1}, cfg.jwt_secret, algorithm=cfg.jwt_algorithm
    )
    with pytest.raises(HTTPException) as caught:
        authentication(cfg)(SimpleNamespace(credentials=token))
    assert caught.value.status_code == 401
