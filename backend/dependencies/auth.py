from dataclasses import dataclass
from typing import Annotated, Optional

import httpx
from fastapi import Depends, Header, HTTPException, status

from config import require_supabase_config


@dataclass(frozen=True)
class AuthenticatedUser:
    id: str
    email: Optional[str] = None


async def get_optional_user(
    authorization: Annotated[Optional[str], Header()] = None,
) -> Optional[AuthenticatedUser]:
    if not authorization:
        return None
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authorization header.")

    token = authorization[7:].strip()
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token.")

    try:
        supabase_url, service_key = require_supabase_config()
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                f"{supabase_url}/auth/v1/user",
                headers={"apikey": service_key, "Authorization": f"Bearer {token}"},
            )
    except (httpx.HTTPError, RuntimeError) as error:
        raise HTTPException(status_code=503, detail="Authentication service is unavailable.") from error

    if response.status_code != 200:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session.")

    user = response.json()
    return AuthenticatedUser(id=user["id"], email=user.get("email"))


async def require_user(
    user: Annotated[Optional[AuthenticatedUser], Depends(get_optional_user)],
) -> AuthenticatedUser:
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in to access saved reviews.")
    return user
