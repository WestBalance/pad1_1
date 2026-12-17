from uuid import UUID
from pydantic import EmailStr
from common.contracts import Input, Output, Title


class Rename(Input):
    name: Title


class Create(Rename):
    id: UUID
    email: EmailStr


class Profile(Output):
    name: str
    email: EmailStr
