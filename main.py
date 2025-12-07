from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer
from datetime import timedelta
from typing import Dict, Any

from models import LoginData, UserCreate, User, UserOut
from db import get_user, add_user
from auth_utils import hash_password, verify_password, create_access_token, decode_access_token, \
    ACCESS_TOKEN_EXPIRE_MINUTES

app = FastAPI(title="JWT Auth API")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


async def get_current_user_payload(token: str = Depends(oauth2_scheme)) -> Dict[str, Any]:
    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload


def require_role(role: str):
    def role_checker(payload: Dict[str, Any] = Depends(get_current_user_payload)):
        roles = payload.get("roles", [])
        if role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Requires role: {role}",
            )
        return payload

    return role_checker


@app.post("/login", tags=["Authentication"])
def login(data: LoginData):
    db_user = get_user(data.username)

    if not db_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if not verify_password(data.password, db_user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    payload = {
        "sub": db_user.username,
        "roles": db_user.roles
    }

    access_token = create_access_token(
        data=payload,
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in_minutes": ACCESS_TOKEN_EXPIRE_MINUTES
    }


@app.post("/users", response_model=UserOut, tags=["Users"],
          dependencies=[Depends(require_role("ROLE_ADMIN"))])
def create_user(user_data: UserCreate):
    hashed_password = hash_password(user_data.password)

    new_user = User(
        username=user_data.username,
        hashed_password=hashed_password,
        roles=user_data.roles
    )

    if not add_user(new_user):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already exists")

    return UserOut(username=new_user.username, roles=new_user.roles)


@app.get("/user_details", response_model=UserOut, tags=["Users"])
def get_user_details(payload: Dict[str, Any] = Depends(get_current_user_payload)):
    username = payload.get("sub")
    roles = payload.get("roles", [])

    return UserOut(username=username, roles=roles)