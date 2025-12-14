import os
import time
from typing import Callable, Optional, Sequence
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from auth.roles import ensure_user_roles, has_required_roles, normalize_roles
from auth.service import AuthService
from db.conn import get_database

# Import API key services
from services.api_key_service import APIKeyService
from services.api_audit_service import APIAuditService

# Only auto-error if authentication is enabled
security = HTTPBearer(auto_error=os.getenv("AUTH_ENABLED", "true").lower() == "true")

def get_auth_service():
    db = get_database()
    user_collection = db["users"]
    return AuthService(user_collection)

def get_api_key_service():
    db = get_database()
    api_key_collection = db["api_keys"]
    return APIKeyService(api_key_collection)

def get_api_audit_service():
    db = get_database()
    api_audit_collection = db["api_audit_logs"]
    return APIAuditService(api_audit_collection)

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    auth_service: AuthService = Depends(get_auth_service),
    api_key_service: APIKeyService = Depends(get_api_key_service),
    api_audit_service: APIAuditService = Depends(get_api_audit_service)
):
    """Dependency to get current user from JWT token or API key"""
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
    
    # Check if it's an API key (starts with kplabs_ or is 64 chars hex)
    if token.startswith("kplabs_") or (len(token) == 64 and all(c in "0123456789abcdef" for c in token.lower())):
        # Validate API key
        api_key_info = api_key_service.validate_api_key(token)
        
        if not api_key_info:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid API key",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Get user from API key
        user = auth_service.get_user_by_id(api_key_info["user_id"])
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found for API key",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Add API key info to user object
        user["_api_key"] = {
            "api_key_id": api_key_info["_id"],
            "key_name": api_key_info.get("name", ""),
            "permissions": api_key_info.get("permissions", []),
            "rate_limit": api_key_info.get("rate_limit", 1000)
        }
        
        # Increment usage counter
        api_key_service.increment_usage(api_key_info["_id"])
        
        return ensure_user_roles(user)
    
    # Otherwise, treat it as JWT token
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

async def get_current_user_with_api_audit(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    auth_service: AuthService = Depends(get_auth_service),
    api_key_service: APIKeyService = Depends(get_api_key_service),
    api_audit_service: APIAuditService = Depends(get_api_audit_service)
):
    """Get current user and log API audit for API key usage"""
    start_time = time.time()
    
    try:
        user = await get_current_user(credentials, auth_service, api_key_service, api_audit_service)
        
        # Log API audit if using API key
        if user.get("_api_key"):
            response_time_ms = int((time.time() - start_time) * 1000)
            
            api_audit_service.log_api_event({
                "api_key_id": user["_api_key"]["api_key_id"],
                "user_id": user["_id"],
                "action": "api_request",
                "endpoint": str(request.url.path),
                "method": request.method,
                "ip_address": request.client.host if request.client else "unknown",
                "user_agent": request.headers.get("user-agent", ""),
                "response_time_ms": response_time_ms,
                "metadata": {
                    "query_params": dict(request.query_params),
                    "path_params": request.path_params
                }
            })
        
        return user
        
    except HTTPException as e:
        # Log failed authentication attempt for API keys
        if credentials and (credentials.credentials.startswith("kplabs_") or 
                          len(credentials.credentials) == 64):
            response_time_ms = int((time.time() - start_time) * 1000)
            
            api_audit_service.log_api_event({
                "api_key_id": "unknown",
                "user_id": "unknown",
                "action": "api_auth_failed",
                "endpoint": str(request.url.path),
                "method": request.method,
                "ip_address": request.client.host if request.client else "unknown",
                "user_agent": request.headers.get("user-agent", ""),
                "response_time_ms": response_time_ms,
                "error_message": str(e.detail),
                "metadata": {
                    "status_code": e.status_code
                }
            })
        
        raise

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
    auth_service: AuthService = Depends(get_auth_service),
    api_key_service: APIKeyService = Depends(get_api_key_service),
    api_audit_service: APIAuditService = Depends(get_api_audit_service)
):
    """Optional dependency to get current user from JWT token or API key (returns None if no auth)"""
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
        
        # Check for API key
        if token.startswith("kplabs_") or (len(token) == 64 and all(c in "0123456789abcdef" for c in token.lower())):
            api_key_info = api_key_service.validate_api_key(token)
            if not api_key_info:
                return None
            
            user = auth_service.get_user_by_id(api_key_info["user_id"])
            if not user or not user.get("is_active", True):
                return None
            
            # Add API key info
            user["_api_key"] = {
                "api_key_id": api_key_info["_id"],
                "key_name": api_key_info.get("name", ""),
                "permissions": api_key_info.get("permissions", []),
                "rate_limit": api_key_info.get("rate_limit", 1000)
            }
            
            # Increment usage
            api_key_service.increment_usage(api_key_info["_id"])
            
            return ensure_user_roles(user)
        
        # Check for JWT token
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