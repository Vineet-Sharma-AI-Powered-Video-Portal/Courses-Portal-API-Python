import secrets
import string
import re
from fastapi import APIRouter, HTTPException, Depends, Request, status, Form, Query
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Dict, Any, Optional, List
import os
import logging
from datetime import datetime, timedelta

from pydantic import BaseModel, validator
from social_auth.service import OpenIDAuthService
from auth.service import AuthService
from auth.dependencies import get_auth_service
from auth.config import get_optional_user
from auth.audit import audit_service, AuditEventTypes
from db.conn import get_database

from utils.validation import validate_object_id
import jwt

logger = logging.getLogger(__name__)

# Store temporary states (in production, use Redis or database)
oauth_states = {}
password_reset_tokens = {}

router = APIRouter()

def get_openid_auth_service():
    return OpenIDAuthService()

# Simple email validation function
def validate_email(email: str) -> bool:
    """Basic email validation without external dependencies"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

# Pydantic models for local authentication
class LocalLoginRequest(BaseModel):
    username: str
    password: str

class LocalRegisterRequest(BaseModel):
    email: str
    username: str
    password: str
    name: Optional[str] = None

    @validator('email')
    def email_valid(cls, v):
        if not validate_email(v):
            raise ValueError('Invalid email format')
        return v

    @validator('password')
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v

    @validator('username')
    def username_alphanumeric(cls, v):
        if not v.replace('_', '').replace('-', '').isalnum():
            raise ValueError('Username must be alphanumeric (underscores and hyphens allowed)')
        if len(v) < 3:
            raise ValueError('Username must be at least 3 characters long')
        if len(v) > 30:
            raise ValueError('Username must be less than 30 characters')
        return v

class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str

    @validator('new_password')
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError('New password must be at least 8 characters long')
        return v

class PasswordResetRequest(BaseModel):
    email: str

    @validator('email')
    def email_valid(cls, v):
        if not validate_email(v):
            raise ValueError('Invalid email format')
        return v

class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str

    @validator('new_password')
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError('New password must be at least 8 characters long')
        return v

class SetPasswordRequest(BaseModel):
    email: str
    password: str

    @validator('email')
    def email_valid(cls, v):
        if not validate_email(v):
            raise ValueError('Invalid email format')
        return v

    @validator('password')
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v

class ConvertToLocalRequest(BaseModel):
    email: str
    password: str

    @validator('email')
    def email_valid(cls, v):
        if not validate_email(v):
            raise ValueError('Invalid email format')
        return v

    @validator('password')
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v

# Local Authentication Endpoints
@router.post("/auth/local/login", response_model=Dict[str, Any])
async def login_local(
    login_data: LocalLoginRequest,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Local username/password login (supports both local and social users with passwords)"""
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true":
        raise HTTPException(status_code=400, detail="Authentication is currently disabled")
    
    # Use hybrid authentication to support both local and social users with passwords
    user = auth_service.authenticate_hybrid_user(login_data.username, login_data.password, request)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password"
        )
    
    # Create tokens
    access_token = auth_service.create_access_token(user)
    refresh_token = auth_service.create_refresh_token(user)
    
    provider = user.get('provider', 'local')
    logger.info(f"Login successful for {provider} user: {user.get('email', 'Unknown')}")
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": auth_service.access_token_expire_minutes * 60,
        "user": user,
        "provider": provider
    }

@router.post("/auth/local/register", response_model=Dict[str, Any])
async def register_local(
    register_data: LocalRegisterRequest,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Register new local user"""
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true":
        raise HTTPException(status_code=400, detail="Authentication is currently disabled")
    
    try:
        # Create new user
        user = auth_service.create_local_user(
            email=register_data.email,
            username=register_data.username,
            password=register_data.password,
            name=register_data.name or register_data.username,
            request=request
        )
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email or username already exists"
            )
        
        # Create tokens for immediate login
        access_token = auth_service.create_access_token(user)
        refresh_token = auth_service.create_refresh_token(user)
        
        logger.info(f"Local registration successful for user: {user.get('email', 'Unknown')}")
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": auth_service.access_token_expire_minutes * 60,
            "user": user,
            "message": "Registration successful"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in local registration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )

@router.post("/auth/local/change-password")
async def change_password(
    password_data: ChangePasswordRequest,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
    current_user: dict = Depends(get_optional_user)
):
    """Change current user's password"""
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true":
        raise HTTPException(status_code=400, detail="Authentication is currently disabled")
    
    user_id = current_user.get("_id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not authenticated"
        )
    
    # Check if user has password (local or hybrid user)
    user_data = auth_service.get_user_by_id(user_id)
    if not user_data or not user_data.get("password_hash"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password change only available for users with passwords"
        )
    
    success = auth_service.change_password(
        user_id=user_id,
        current_password=password_data.current_password,
        new_password=password_data.new_password,
        request=request
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect or user not found"
        )
    
    return {"message": "Password changed successfully"}

@router.post("/auth/local/check-username")
async def check_username_availability(
    username: str,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Check if username is available"""
    try:
        existing_user = auth_service.user_collection.find_one({
            "username": username
        })
        
        return {"available": existing_user is None}
        
    except Exception as e:
        logger.error(f"Error checking username availability: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error checking username availability"
        )

@router.post("/auth/local/check-email")
async def check_email_availability(
    email: str,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Check if email is available"""
    try:
        existing_user = auth_service.user_collection.find_one({
            "email": email
        })
        
        return {"available": existing_user is None}
        
    except Exception as e:
        logger.error(f"Error checking email availability: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error checking email availability"
        )

@router.post("/auth/local/forgot-password")
async def forgot_password(
    reset_request: PasswordResetRequest,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Request password reset"""
    try:
        # Find user by email
        user = auth_service.user_collection.find_one({
            "email": reset_request.email,
            "is_active": True
        })
        
        if user and user.get("password_hash"):
            # Generate reset token
            token = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(32))
            password_reset_tokens[token] = {
                "user_id": str(user["_id"]),
                "email": reset_request.email,
                "expires": datetime.utcnow() + timedelta(hours=1)  # 1 hour expiry
            }
            
            # Log password reset request
            auth_service.log_auth_event(
                event_type=AuditEventTypes.PASSWORD_RESET_REQUEST,
                user_data=user,
                request=request
            )
            
            # In production, send email with reset link
            logger.info(f"Password reset token generated for user: {reset_request.email} - Token: {token}")
            # TODO: Send email with reset link containing the token
        
        # Always return success to prevent email enumeration
        return {"message": "If the email exists and has a password, a reset link has been sent"}
        
    except Exception as e:
        logger.error(f"Error in forgot password: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing password reset request"
        )

@router.post("/auth/local/reset-password")
async def reset_password(
    reset_data: PasswordResetConfirm,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Reset password using token"""
    try:
        # Verify token
        token_data = password_reset_tokens.get(reset_data.token)
        if not token_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired reset token"
            )
        
        # Check token expiration
        if datetime.utcnow() > token_data["expires"]:
            del password_reset_tokens[reset_data.token]
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Reset token has expired"
            )
        
        # Reset password
        success = auth_service.reset_password(token_data["user_id"], reset_data.new_password, request)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to reset password"
            )
        
        # Remove used token
        del password_reset_tokens[reset_data.token]
        
        return {"message": "Password reset successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resetting password: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error resetting password"
        )

# Hybrid Authentication Endpoints
@router.post("/auth/hybrid/login", response_model=Dict[str, Any])
async def login_hybrid(
    login_data: LocalLoginRequest,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Hybrid login - works for both local users and social users with passwords"""
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true":
        raise HTTPException(status_code=400, detail="Authentication is currently disabled")
    
    # Authenticate user using hybrid method
    user = auth_service.authenticate_hybrid_user(login_data.username, login_data.password, request)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password"
        )
    
    # Create tokens
    access_token = auth_service.create_access_token(user)
    refresh_token = auth_service.create_refresh_token(user)
    
    provider = user.get('provider', 'unknown')
    logger.info(f"Hybrid login successful for {provider} user: {user.get('email', 'Unknown')}")
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": auth_service.access_token_expire_minutes * 60,
        "user": user,
        "provider": provider
    }

@router.post("/auth/hybrid/set-password")
async def set_password_for_social_user(
    password_data: SetPasswordRequest,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Set password for existing social user (hybrid approach - keeps original provider)"""
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true":
        raise HTTPException(status_code=400, detail="Authentication is currently disabled")
    
    user = auth_service.set_password_for_social_user(password_data.email, password_data.password, request)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User not found, already has password, or is a local user"
        )
    
    return {
        "message": "Password set successfully. You can now login with email and password.",
        "user": user
    }

@router.post("/auth/hybrid/convert-to-local")
async def convert_social_to_local_user(
    convert_data: ConvertToLocalRequest,
    request: Request,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Convert social user to local user by setting password"""
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true":
        raise HTTPException(status_code=400, detail="Authentication is currently disabled")
    
    user = auth_service.convert_social_to_local_user(convert_data.email, convert_data.password, request)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User not found, already has password, or is a local user"
        )
    
    return {
        "message": "Account converted to local authentication successfully.",
        "user": user
    }

@router.get("/auth/hybrid/can-set-password/{email}")
async def check_can_set_password(
    email: str,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Check if a social user can set a password"""
    try:
        if not validate_email(email):
            raise HTTPException(status_code=400, detail="Invalid email format")
        
        # Find social user by email
        user = auth_service.user_collection.find_one({
            "email": email,
            "provider": {"$ne": "local"},
            "is_active": True
        })
        
        if not user:
            return {
                "can_set_password": False,
                "reason": "User not found or is already a local user"
            }
        
        # Check if user already has password
        if user.get("password_hash"):
            return {
                "can_set_password": False,
                "reason": "Password already set for this user"
            }
        
        return {
            "can_set_password": True,
            "user": {
                "email": user.get("email"),
                "provider": user.get("provider"),
                "name": user.get("name")
            }
        }
        
    except Exception as e:
        logger.error(f"Error checking password setup capability: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error checking password setup capability"
        )

# Social Authentication Endpoints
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
    request: Request,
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
    
    # Log social login success
    auth_service.log_auth_event(
        event_type=AuditEventTypes.LOGIN_SUCCESS,
        user_data=user,
        details={"provider": provider, "method": "social"},
        request=request
    )
    
    # Create both access and refresh tokens
    access_token = auth_service.create_access_token(user)
    refresh_token = auth_service.create_refresh_token(user)
    
    # Create redirect URL with tokens
    redirect_url = f"{redirect_uri}?access_token={access_token}&refresh_token={refresh_token}&token_type=bearer&user_id={user.get('_id', '')}"
    
    print(f"Redirecting to: {redirect_url}")
    return RedirectResponse(url=redirect_url)

# Common Authentication Endpoints
@router.post("/auth/refresh", response_model=Dict[str, Any])
async def refresh_tokens(
    refresh_token: str = Form(..., description="Refresh token"),  # Has default
    request: Request = None,  # Has default - should come after parameters without defaults
    auth_service: AuthService = Depends(get_auth_service)  # Has default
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
    
    # Log token refresh
    if tokens.get("user"):
        auth_service.log_auth_event(
            event_type=AuditEventTypes.TOKEN_REFRESH,
            user_data=tokens["user"],
            request=request
        )
    
    return tokens

@router.post("/auth/refresh-json", response_model=Dict[str, Any])
async def refresh_tokens_json(
    request: Request,
    request_data: Dict[str, Any],
    auth_service: AuthService = Depends(get_auth_service)
):
    """Refresh access token using refresh token (JSON body)"""
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true":
        raise HTTPException(status_code=400, detail="Authentication is disabled")
    
    refresh_token = request_data.get("refresh_token")
    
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
    
    # Log token refresh
    if tokens.get("user"):
        auth_service.log_auth_event(
            event_type=AuditEventTypes.TOKEN_REFRESH,
            user_data=tokens["user"],
            request=request
        )
    
    return tokens

@router.post("/auth/revoke")
async def revoke_tokens(
    request: Request,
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
    
    success = auth_service.revoke_tokens(user_id, request)
    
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
async def logout(
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
    current_user: dict = Depends(get_optional_user)
):
    """Logout user (client should discard tokens)"""
    if current_user and current_user.get("_id"):
        auth_service.log_auth_event(
            event_type=AuditEventTypes.LOGOUT,
            user_data=current_user,
            request=request
        )
    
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

@router.get("/auth/providers")
async def get_available_auth_providers():
    """Get available authentication providers"""
    auth_enabled = os.getenv("AUTH_ENABLED", "true").lower() == "true"
    
    providers = {
        "local": {
            "enabled": auth_enabled,
            "features": ["login", "register", "password_reset"]
        },
        "hybrid": {
            "enabled": auth_enabled,
            "features": ["login", "set_password", "convert_to_local"]
        },
        "google": {
            "enabled": auth_enabled and bool(os.getenv("GOOGLE_OAUTH_CLIENT_ID")),
            "features": ["login"]
        }
    }
    
    return {
        "authentication_enabled": auth_enabled,
        "providers": providers
    }

@router.get("/auth/local/profile")
async def get_local_user_profile(
    auth_service: AuthService = Depends(get_auth_service),
    current_user: dict = Depends(get_optional_user)
):
    """Get profile information for local users"""
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true":
        raise HTTPException(status_code=400, detail="Authentication is disabled")
    
    user_id = current_user.get("_id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not authenticated"
        )
    
    # Get full user data from database
    user = auth_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Return profile information (excluding sensitive data)
    profile_data = {
        "email": user.get("email"),
        "username": user.get("username"),
        "name": user.get("name"),
        "provider": user.get("provider"),
        "roles": user.get("roles", []),
        "is_active": user.get("is_active", True),
        "email_verified": user.get("email_verified", False),
        "created_at": user.get("created_at"),
        "last_login": user.get("last_login")
    }
    
    return profile_data

@router.put("/auth/local/profile")
async def update_local_user_profile(
    profile_data: Dict[str, Any],
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
    current_user: dict = Depends(get_optional_user)
):
    """Update local user profile"""
    if not os.getenv("AUTH_ENABLED", "true").lower() == "true":
        raise HTTPException(status_code=400, detail="Authentication is disabled")
    
    user_id = current_user.get("_id")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not authenticated"
        )
    
    # Check if user is a local user
    if current_user.get("provider") != "local":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Profile updates only available for local users"
        )
    
    try:
        # Only allow certain fields to be updated
        allowed_fields = ["name", "username"]
        update_data = {}
        
        for field in allowed_fields:
            if field in profile_data:
                update_data[field] = profile_data[field]
        
        # Check username uniqueness if username is being updated
        if "username" in update_data:
            existing_user = auth_service.user_collection.find_one({
                "username": update_data["username"],
                "provider": "local",
                "_id": {"$ne": current_user.get("_id")}
            })
            
            if existing_user:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Username already taken"
                )
        
        if not update_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid fields to update"
            )
        
        # Add updated_at timestamp
        update_data["updated_at"] = datetime.utcnow()
        
        # Update user in database
        result = auth_service.user_collection.update_one(
            {"_id": current_user.get("_id")},
            {"$set": update_data}
        )
        
        if result.modified_count == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No changes made to profile"
            )
        
        # Log profile update
        auth_service.log_auth_event(
            event_type=AuditEventTypes.PROFILE_UPDATE,
            user_data=current_user,
            details={"updated_fields": list(update_data.keys())},
            request=request
        )
        
        # Get updated user data
        updated_user = auth_service.get_user_by_id(user_id)
        
        return {
            "message": "Profile updated successfully",
            "user": updated_user
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error updating profile"
        )

# Audit Endpoints (Admin Only)
@router.get("/admin/audit/events", response_model=List[Dict[str, Any]])
async def get_audit_events(
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    hours: int = Query(24, description="Hours to look back"),
    limit: int = Query(100, ge=1, le=1000),
    auth_service: AuthService = Depends(get_auth_service),
    current_user: dict = Depends(get_optional_user)
):
    """Get audit events (admin only)"""
    # Check if user is admin
    if not current_user.get("is_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    try:
        event_types = [event_type] if event_type else None
        
        if user_id:
            events = audit_service.get_user_events(user_id, event_types, limit)
        else:
            events = audit_service.get_recent_events(hours, event_types, limit)
        
        return events
        
    except Exception as e:
        logger.error(f"Error retrieving audit events: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error retrieving audit events"
        )

@router.get("/admin/audit/security-report", response_model=Dict[str, Any])
async def get_security_report(
    hours: int = Query(24, description="Hours to look back"),
    auth_service: AuthService = Depends(get_auth_service),
    current_user: dict = Depends(get_optional_user)
):
    """Get security report (admin only)"""
    # Check if user is admin
    if not current_user.get("is_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    try:
        events = audit_service.get_recent_events(hours)
        
        # Generate report
        total_events = len(events)
        failed_logins = len([e for e in events if e["event_type"] == AuditEventTypes.LOGIN_FAILED])
        successful_logins = len([e for e in events if e["event_type"] == AuditEventTypes.LOGIN_SUCCESS])
        registrations = len([e for e in events if e["event_type"] == AuditEventTypes.REGISTER])
        password_resets = len([e for e in events if e["event_type"] == AuditEventTypes.PASSWORD_RESET_COMPLETE])
        
        # Top failed login emails
        failed_emails = {}
        for event in events:
            if event["event_type"] == AuditEventTypes.LOGIN_FAILED and event.get("email"):
                failed_emails[event["email"]] = failed_emails.get(event["email"], 0) + 1
        
        top_failed_emails = sorted(failed_emails.items(), key=lambda x: x[1], reverse=True)[:10]
        
        return {
            "report_period_hours": hours,
            "total_events": total_events,
            "successful_logins": successful_logins,
            "failed_logins": failed_logins,
            "new_registrations": registrations,
            "password_resets": password_resets,
            "top_failed_login_emails": [{"email": email, "attempts": count} for email, count in top_failed_emails],
            "suspicious_activity": failed_logins > 50  # Threshold for suspicious activity
        }
        
    except Exception as e:
        logger.error(f"Error generating security report: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error generating security report"
        )