import os
from typing import Optional
from functools import wraps
from fastapi import Depends, HTTPException, status
from typing import Callable, Any

def is_auth_enabled() -> bool:
    """Check if authentication is enabled via environment variable"""
    auth_enabled = os.getenv("AUTH_ENABLED", "true").lower()
    return auth_enabled in ("true", "1", "yes", "on")

def get_optional_user_dependency():
    """
    Returns the appropriate dependency based on AUTH_ENABLED setting
    """
    if is_auth_enabled():
        from auth.dependencies import get_current_active_user
        return get_current_active_user
    else:
        # Return a dummy user when auth is disabled
        async def get_dummy_user():
            return {
                "_id": "691c7c20cd9a938e4f8b1592",
                "email": "dummy@example.com",
                "name": "Dummy User",
                "is_active": True,
                "is_admin": False,
                "provider": "none",
                "roles": ["learner"],
            }
        return get_dummy_user

def get_optional_admin_dependency():
    """
    Returns the appropriate admin dependency based on AUTH_ENABLED setting
    """
    if is_auth_enabled():
        from auth.dependencies import get_current_admin_user
        return get_current_admin_user
    else:
        # Return a dummy admin user when auth is disabled
        async def get_dummy_admin_user():
            return {
                "_id": "691c7c20cd9a938e4f8b1592",
                "email": "admin@example.com",
                "name": "Dummy Admin",
                "is_active": True,
                "is_admin": True,
                "provider": "none",
                "roles": ["admin"],
            }
        return get_dummy_admin_user

# Create the dependencies based on environment configuration
get_optional_user = get_optional_user_dependency()
get_optional_admin = get_optional_admin_dependency()