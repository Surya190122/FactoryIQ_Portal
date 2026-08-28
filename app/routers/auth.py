"""Demo login endpoint for the FactoryIQ portal.

This is intentionally simple for the assessment/demo project. In production,
replace the in-memory password check with OAuth2/JWT/SSO and a real identity provider.
"""
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.auth import _DEMO_USERS

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

DEMO_PASSWORD = "factoryiq123"


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    message: str
    username: str
    role: str
    customer_account_id: int | None = None
    site_ids: list[int] = []


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest):
    user = _DEMO_USERS.get(payload.username)
    if not user or payload.password != DEMO_PASSWORD:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    return LoginResponse(
        message="Login successful",
        username=user.username,
        role=user.role,
        customer_account_id=user.customer_account_id,
        site_ids=user.site_ids,
    )
