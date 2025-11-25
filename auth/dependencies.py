import os
from typing import Callable, Optional, Sequence

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from auth.roles import ensure_user_roles, has_required_roles, normalize_roles
from auth.service import AuthService
from db.conn import get_database

# Only auto-error if authentication is enabled
security = HTTPBearer(auto_error=os.getenv("AUTH_ENABLED", "true").lower() == "true")

def get_auth_service():
    db = get_database()
    user_collection = db["users"]
    return AuthService(user_collection)

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    auth_service: AuthService = Depends(get_auth_service)
):
    """Dependency to get current user from JWT token"""
    # If auth is disabled and no credentials provided, return dummy user
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true" and not credentials:
        user = ensure_user_roles({
            "_id": "691c7c20cd9a938e4f8b1592",
            "email": "dummy@example.com", 
            "name": "Dummy User",
            "is_active": True,
            "is_admin": False,
            "provider": "none",
            "roles": ["learner"],
        })
        return user
    
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials
    
    token_data = auth_service.verify_token(token)
    if token_data is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = auth_service.get_user_by_id(token_data.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return ensure_user_roles(user)

async def get_current_active_user(
    current_user: dict = Depends(get_current_user)
):
    """Dependency to get current active user"""
    if not current_user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    return current_user

async def get_current_admin_user(
    current_user: dict = Depends(get_current_active_user)
):
    """Dependency to get current admin user"""
    if not has_required_roles(current_user, ["admin"], allow_admin_override=False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user

async def get_current_active_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    auth_service: AuthService = Depends(get_auth_service)
):
    """Optional dependency to get current user from JWT token (returns None if no auth)"""
    try:
        # If auth is disabled and no credentials provided, return dummy user
        if not os.getenv("AUTH_ENABLED", "true").lower() == "true" and not credentials:
            return ensure_user_roles({
                "_id": "691c7c20cd9a938e4f8b1592",
                "email": "dummy@example.com", 
                "name": "Dummy User",
                "is_active": True,
                "is_admin": False,
                "provider": "none",
                "roles": ["learner"],
            })
        
        if not credentials:
            return None
        
        token = credentials.credentials
        token_data = auth_service.verify_token(token)
        if token_data is None:
            return None
        
        user = auth_service.get_user_by_id(token_data.user_id)
        if user is None or not user.get("is_active", True):
            return None
        
        return ensure_user_roles(user)
    except Exception:
        return None


def require_roles(
    required_roles: Sequence[str],
    *,
    require_all: bool = False,
    allow_admin_override: bool = True,
) -> Callable:
    """
    Build a dependency that ensures the current user has specific roles.
    """
    normalized = normalize_roles(required_roles, ensure_default=False)
    if not normalized:
        raise ValueError("At least one role must be specified for role requirement checks.")

    async def dependency(current_user: dict = Depends(get_current_active_user)):
        if not has_required_roles(
            current_user,
            normalized,
            require_all=require_all,
            allow_admin_override=allow_admin_override,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient role permissions",
            )
        return current_user

    return dependency