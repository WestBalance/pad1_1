from common.contracts import Input, Title
from pydantic import BaseModel, EmailStr, Field, SecretStr
from uuid import UUID


class Credentials(Input):
    email: EmailStr
    password: SecretStr = Field(min_length=8, max_length=256)


class Registration(Credentials):
    name: Title


class Identity(BaseModel):
    id: UUID


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
