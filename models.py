from pydantic import BaseModel, Field
from typing import List


class User(BaseModel):
    username: str
    hashed_password: str
    roles: List[str] = Field(default_factory=list)


class LoginData(BaseModel):
    username: str
    password: str


class UserCreate(BaseModel):
    username: str
    password: str
    roles: List[str] = Field(default_factory=list)


class UserOut(BaseModel):
    username: str
    roles: List[str]