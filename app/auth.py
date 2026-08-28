"""
Role-based access control (Requirement #7: "Role-based access and customer
segregation: users see only their programs/projects/sites and permitted artifacts").

This is a deliberately simple, swappable auth layer:
- Identity comes from an `X-User` header (demo credential).
- In production, replace `get_current_user` with real OAuth2/JWT/SSO
  verification -- everything downstream (role checks, customer scoping)
  stays the same.

Roles map to the "Primary Users & Role-Based Views" section of the spec:
  - internal_engineering
  - internal_quality
  - internal_supply_chain
  - internal_after_sales
  - internal_program_mgmt
  - customer            (scoped to their own account/programs/sites only)
  - admin                (sees everything)
"""
from dataclasses import dataclass, field
from typing import Optional

from fastapi import Header, HTTPException, status

INTERNAL_ROLES = {
    "admin",
    "internal_program_mgmt",
    "internal_engineering",
    "internal_quality",
    "internal_supply_chain",
    "internal_after_sales",
}


@dataclass
class User:
    username: str
    role: str
    customer_account_id: Optional[int] = None  # set only for role == "customer"
    site_ids: list[int] = field(default_factory=list)  # sites this user may view


# --- Demo user directory -----------------------------------------------
# Swap this for a real identity provider lookup. Kept in-memory & simple
# on purpose so the RBAC logic in routers is easy to follow.
_DEMO_USERS = {
    "admin": User(username="admin", role="admin"),
    "pm.alice": User(username="pm.alice", role="internal_program_mgmt"),
    "eng.bob": User(username="eng.bob", role="internal_engineering"),
    "qa.carol": User(username="qa.carol", role="internal_quality"),
    "sc.dave": User(username="sc.dave", role="internal_supply_chain"),
    "svc.erin": User(username="svc.erin", role="internal_after_sales"),
    # Customer users are segregated to one customer account + specific sites.
    "cust.acme": User(username="cust.acme", role="customer", customer_account_id=1, site_ids=[1]),
    "cust.globex": User(username="cust.globex", role="customer", customer_account_id=2, site_ids=[2, 3]),
}


def get_current_user(x_user: str = Header(..., description="Demo auth: username from the directory below")) -> User:
    user = _DEMO_USERS.get(x_user)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Unknown user '{x_user}'. Valid demo users: {list(_DEMO_USERS)}",
        )
    return user


def require_roles(*allowed_roles: str):
    """Dependency factory: require the caller's role to be in `allowed_roles` (admin always passes)."""
    from fastapi import Depends

    def _dep(user: User = Depends(get_current_user)):
        if user.role not in allowed_roles and user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role}' is not permitted. Allowed: {allowed_roles}",
            )
        return user

    return _dep


def customer_scope_filter(user: User):
    """
    Returns the customer_account_id to filter by, or None if the user
    (internal staff/admin) is allowed to see all accounts.
    """
    if user.role == "customer":
        return user.customer_account_id
    return None
