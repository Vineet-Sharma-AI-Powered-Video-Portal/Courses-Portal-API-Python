import secrets
from fastapi import APIRouter, HTTPException, Depends, Request, status
from fastapi.responses import RedirectResponse
from typing import Dict, Any
import os

from social_auth.service import OpenIDAuthService
from auth.service import AuthService
from auth.dependencies import get_auth_service
from auth.config import get_optional_user
from db.conn import get_database

router = APIRouter()

# Store temporary states (in production, use Redis or database)
oauth_states = {}

def get_openid_auth_service():
    return OpenIDAuthService()

@router.get("/auth/{provider}/login")
async def login_with_provider(
    provider: str,
    request: Request,
    openid_service: OpenIDAuthService = Depends(get_openid_auth_service)
):
    """Initiate OAuth flow with specified provider"""
    # If auth is disabled, return informative message
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true":
        return {"message": "Authentication is currently disabled"}
    
    if provider not in ["google"]:  # Add more providers as needed
        raise HTTPException(status_code=400, detail="Unsupported provider")
    
    # Generate state parameter for CSRF protection
    state = secrets.token_urlsafe(32)
    oauth_states[state] = True
    
    authorization_url = openid_service.get_authorization_url(provider, state)
    
    if not authorization_url:
        raise HTTPException(status_code=400, detail="Failed to generate authorization URL")
    
    return RedirectResponse(authorization_url)

@router.get("/auth/{provider}/callback")
async def auth_callback(
    provider: str,
    code: str,
    state: str,
    openid_service: OpenIDAuthService = Depends(get_openid_auth_service),
    auth_service: AuthService = Depends(get_auth_service)
):
    """Handle OAuth callback"""
    # If auth is disabled, return informative message
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true":
        return {"message": "Authentication is currently disabled"}
    
    # Verify state parameter
    if state not in oauth_states:
        raise HTTPException(status_code=400, detail="Invalid state parameter")
    
    # Remove used state
    del oauth_states[state]
    
    # Exchange code for user profile
    profile_data = await openid_service.authenticate(provider, code)
    
    if not profile_data:
        raise HTTPException(status_code=400, detail="Authentication failed")
    
    # Create or update user
    user = auth_service.create_or_update_user(profile_data)
    
    # Create JWT token
    access_token = auth_service.create_access_token(user)
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }

@router.get("/auth/me", response_model=Dict[str, Any])
async def get_current_user_info(
    current_user: dict = Depends(get_optional_user)
):
    """Get current user information"""
    return current_user

@router.post("/auth/logout")
async def logout():
    """Logout user (client should discard token)"""
    return {"message": "Successfully logged out"}

@router.get("/auth/status")
async def get_auth_status():
    """Check if authentication is enabled"""
    auth_enabled = os.getenv("AUTH_ENABLED", "true").lower() == "true"
    return {
        "authentication_enabled": auth_enabled,
        "message": "Authentication is enabled" if auth_enabled else "Authentication is disabled"
    }