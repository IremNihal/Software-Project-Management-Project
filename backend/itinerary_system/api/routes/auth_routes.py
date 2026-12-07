"""Authentication endpoints for TECH-03."""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from ...token_service import create_access_token


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


class LoginIn(BaseModel):
    username: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, request: Request):
    """Authenticate a user and issue an access token."""

    user_repo = request.app.state.user_repo

    user = user_repo.authenticate(
        data.username,
        data.password,
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(
        user.id,
        request.app.state.secret_key,
    )

    return TokenOut(access_token=token)