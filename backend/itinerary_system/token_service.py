"""JWT access token management for TECH-03."""

from datetime import datetime, timedelta, timezone

import jwt


ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


def create_access_token(user_id: str, secret_key: str) -> str:
    """Create a signed access token for an authenticated user."""

    now = datetime.now(timezone.utc)

    payload = {
        "sub": user_id,
        "iat": now,
        "exp": now + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        ),
    }

    return jwt.encode(
        payload,
        secret_key,
        algorithm=ALGORITHM,
    )


def decode_access_token(
    token: str, secret_key: str
) -> str | None:
    """Validate a token and return the authenticated user ID."""

    try:
        payload = jwt.decode(
            token,
            secret_key,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "iat", "exp"]},
        )

        user_id = payload.get("sub")

        return user_id if isinstance(user_id, str) else None

    except jwt.InvalidTokenError:
        return None