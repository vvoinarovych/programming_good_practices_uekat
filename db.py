from __future__ import annotations

from models import User
from typing import Dict
import bcrypt

SECRET_FOR_DEMO = "demo_key".encode('utf-8')

def get_initial_hashed_password(password: str) -> bytes:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

USERS_DB: Dict[str, User] = {
    "admin": User(
        username="admin",
        hashed_password=get_initial_hashed_password("admin123").decode('utf-8'),
        roles=["ROLE_ADMIN", "ROLE_USER"]
    ),
    "user1": User(
        username="user1",
        hashed_password=get_initial_hashed_password("password").decode('utf-8'),
        roles=["ROLE_USER"]
    )
}

def get_user(username: str) -> User | None:
    return USERS_DB.get(username)

def add_user(user: User):
    if user.username in USERS_DB:
        return False
    USERS_DB[user.username] = user
    return True