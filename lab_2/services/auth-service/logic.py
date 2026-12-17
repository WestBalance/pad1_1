from datetime import datetime, timedelta, timezone
from hashlib import scrypt
import secrets, jwt
from fastapi import HTTPException
from common.runtime import call
from common.storage import save
from .models import Account
from .config import settings


def digest(password, salt):
    return scrypt(
        password.get_secret_value().encode(),
        salt=bytes.fromhex(salt),
        n=2**15,
        r=8,
        p=3,
        maxmem=67108864,
    ).hex()


def matches(account, password):
    salt, stored = account.password_hash.split(":")
    return secrets.compare_digest(stored, digest(password, salt))


def register(db, data):
    email = data.email.lower()
    account = db.query(Account).filter_by(email=email).first()
    if account:
        if account.active or not matches(account, data.password):
            raise HTTPException(409, "Email already registered")
    else:
        salt = secrets.token_hex(16)
        account = save(
            db,
            Account(
                email=email, password_hash=salt + ":" + digest(data.password, salt)
            ),
        )
    # A retry after a timeout reuses the pending identity.
    call(
        settings,
        settings.user_url + "/internal/users",
        "POST",
        private=True,
        json=dict(id=account.id, name=data.name, email=email),
    )
    account.active = True
    return save(db, account)


def login(db, data):
    account = db.query(Account).filter_by(email=data.email.lower(), active=True).first()
    if not account or not matches(account, data.password):
        raise HTTPException(401, "Invalid credentials")
    expiry = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_minutes)
    return {
        "access_token": jwt.encode(
            {"sub": account.id, "exp": expiry},
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )
    }
