import secrets
from fastapi import APIRouter, HTTPException, Depends, Request, status, Form
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Dict, Any, Optional
import os
import logging

from social_auth.service import OpenIDAuthService
from auth.service import AuthService
from auth.dependencies import get_auth_service
from auth.config import get_optional_user
from db.conn import get_database

from utils.validation import validate_object_id
import jwt  # Add this if not already imported
from datetime import datetime  # Add this if not already imported

router = APIRouter()
logger = logging.getLogger(__name__)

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
    print("auth URL: " + authorization_url)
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
    print("Provider " + provider + "Code " + code + " state " + state )
    # Verify state parameter
    if state not in oauth_states:
        raise HTTPException(status_code=400, detail="Invalid state parameter")
    
        # Get stored state data
    #state_data = oauth_states[state]
    #redirect_uri = state_data.get("redirect_uri", os.getenv("FRONTEND_URL", "http://localhost:3000") + "/auth/callback")
    #redirect_uri = "http://localhost:3000" + "/auth/callback"
    redirect_uri = "http://192.168.1.8:3000" + "/auth/callback"
    print("PY Callback : " + redirect_uri)
    # Remove used state
    del oauth_states[state]
    
    # Exchange code for user profile
    profile_data = await openid_service.authenticate(provider, code)
    
    if not profile_data:
        raise HTTPException(status_code=400, detail="Authentication failed")
    
    # Create or update user
    user = auth_service.create_or_update_user(profile_data)
    
    # Create both access and refresh tokens
    access_token = auth_service.create_access_token(user)
    refresh_token = auth_service.create_refresh_token(user)
    
    # Create redirect URL with tokens
    # Using query parameters (simpler)
    redirect_url = f"{redirect_uri}?access_token={access_token}&refresh_token={refresh_token}&token_type=bearer&user_id={user.get('_id', '')}"
    
    # For better security, you might want to use HTTP-only cookies instead
    # But for now, we'll use URL parameters
    
    print(f"Redirecting to: {redirect_url}")
   # return RedirectResponse(
    #     url=redirect_url, 
    #     status_code=303  # Use 303 See Other for GET after POST
    # )
    return RedirectResponse(url=redirect_url)
    # return {
    #     "access_token": access_token,
    #     "refresh_token": refresh_token,
    #     "token_type": "bearer",
    #     "expires_in": auth_service.access_token_expire_minutes * 60,  # seconds
    #     "user": user,
    #     "Ser" : " srv "
    # }

@router.post("/auth/refresh", response_model=Dict[str, Any])
async def refresh_tokens(
    refresh_token: str = Form(..., description="Refresh token"),
    auth_service: AuthService = Depends(get_auth_service)
):
    """Refresh access token using refresh token"""
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true":
        raise HTTPException(status_code=400, detail="Authentication is disabled")
    
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Refresh token is required"
        )
    
    # Refresh tokens
    tokens = auth_service.refresh_tokens(refresh_token)
    
    if not tokens:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )
    
    return tokens

@router.post("/auth/refresh-json", response_model=Dict[str, Any])
async def refresh_tokens_json(
    request: Dict[str, Any],
    auth_service: AuthService = Depends(get_auth_service)
):
    """Refresh access token using refresh token (JSON body)"""
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true":
        raise HTTPException(status_code=400, detail="Authentication is disabled")
    
    refresh_token = request.get("refresh_token")
    
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Refresh token is required"
        )
    
    # Refresh tokens
    tokens = auth_service.refresh_tokens(refresh_token)
    
    if not tokens:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )
    
    return tokens

@router.post("/auth/revoke")
async def revoke_tokens(
    auth_service: AuthService = Depends(get_auth_service),
    current_user: dict = Depends(get_optional_user)
):
    """Revoke all tokens for the current user"""
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true":
        return {"message": "Authentication is disabled"}
    
    user_id = current_user.get("_id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not authenticated"
        )
    
    success = auth_service.revoke_tokens(user_id)
    
    if success:
        return {"message": "All tokens revoked successfully"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to revoke tokens"
        )

@router.get("/auth/me", response_model=Dict[str, Any])
async def get_current_user_info(
    current_user: dict = Depends(get_optional_user)
):
    """Get current user information"""
    return current_user

@router.post("/auth/logout")
async def logout():
    """Logout user (client should discard tokens)"""
    return {"message": "Successfully logged out. Please discard your tokens."}

@router.get("/auth/status")
async def get_auth_status():
    """Check if authentication is enabled"""
    auth_enabled = os.getenv("AUTH_ENABLED", "true").lower() == "true"
    return {
        "authentication_enabled": auth_enabled,
        "message": "Authentication is enabled" if auth_enabled else "Authentication is disabled"
    }

@router.get("/auth/token-info")
async def get_token_info(
    credentials: HTTPAuthorizationCredentials = Depends(HTTPBearer()),
    auth_service: AuthService = Depends(get_auth_service)
):
    """Get information about the current token"""
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true":
        return {"message": "Authentication is disabled"}
    
    token = credentials.credentials
    token_data = auth_service.verify_token(token)
    
    if not token_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    # Get additional token info without decoding again
    try:
        payload = jwt.decode(token, auth_service.secret_key, algorithms=[auth_service.algorithm], options={"verify_exp": False})
        expires_at = datetime.fromtimestamp(payload["exp"]) if "exp" in payload else None
        issued_at = datetime.fromtimestamp(payload["iat"]) if "iat" in payload else None
        
        return {
            "user_id": token_data.user_id,
            "email": token_data.email,
            "is_admin": token_data.is_admin,
            "token_type": payload.get("token_type", "unknown"),
            "expires_at": expires_at.isoformat() if expires_at else None,
            "issued_at": issued_at.isoformat() if issued_at else None,
            "seconds_remaining": (expires_at - datetime.utcnow()).total_seconds() if expires_at else None
        }
    except Exception as e:
        logger.error(f"Error getting token info: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not decode token"
        )