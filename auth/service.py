import logging
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from fastapi import Request

import jwt
from bson import ObjectId
from passlib.context import CryptContext

from auth.models import UserModel, TokenData
from auth.roles import ensure_user_roles, normalize_roles, normalize_role_name
from auth.audit import audit_service, AuditEventTypes
from utils.validation import validate_object_id

logger = logging.getLogger(__name__)

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    def __init__(self, user_collection):
        self.user_collection = user_collection
        self.secret_key = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
        self.algorithm = "HS256"
        self.access_token_expire_minutes = int(os.getenv("JWT_EXPIRE_MINUTES", "30"))
        self.refresh_token_expire_days = int(os.getenv("JWT_REFRESH_EXPIRE_DAYS", "7"))

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def get_password_hash(password: str) -> str:
        """Generate password hash"""
        return pwd_context.hash(password)

    def _get_client_ip(self, request: Optional[Request] = None) -> str:
        """Extract client IP address from request"""
        if not request:
            return "unknown"
        
        # Check for forwarded IP first (behind proxy)
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        # Check for real IP header
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # Fall back to client host
        if hasattr(request, 'client') and request.client:
            return request.client.host
        
        return "unknown"

    def _get_user_agent(self, request: Optional[Request] = None) -> str:
        """Extract user agent from request"""
        if not request:
            return "unknown"
        return request.headers.get("user-agent", "unknown")

    def log_auth_event(self, event_type: str, user_data: Optional[Dict[str, Any]] = None, 
                      email: Optional[str] = None, success: bool = True, 
                      details: Optional[Dict[str, Any]] = None, request: Optional[Request] = None):
        """Log authentication events with request context"""
        ip_address = self._get_client_ip(request)
        user_agent = self._get_user_agent(request)
        
        user_id = user_data.get("_id") if user_data else None
        user_email = email or (user_data.get("email") if user_data else None)
        
        audit_service.log_event(
            event_type=event_type,
            user_id=user_id,
            email=user_email,
            ip_address=ip_address,
            user_agent=user_agent,
            details=details,
            success=success
        )

    def authenticate_local_user(self, username: str, password: str, request: Optional[Request] = None) -> Optional[Dict[str, Any]]:
        """Authenticate local user with username/email and password"""
        try:
            # Find user by username or email
            user = self.user_collection.find_one({
                "$or": [
                    {"username": username},
                    {"email": username}
                ],
                "provider": "local",
                "is_active": True
            })
            
            if not user:
                self.log_auth_event(
                    event_type=AuditEventTypes.LOGIN_FAILED,
                    email=username,
                    success=False,
                    details={"reason": "user_not_found", "username": username},
                    request=request
                )
                logger.warning(f"Local authentication failed: User not found - {username}")
                return None
            
            # Verify password
            if not self.verify_password(password, user.get("password_hash", "")):
                self.log_auth_event(
                    event_type=AuditEventTypes.LOGIN_FAILED,
                    user_data=user,
                    success=False,
                    details={"reason": "invalid_password", "provider": user.get("provider")},
                    request=request
                )
                logger.warning(f"Local authentication failed: Invalid password for user - {username}")
                return None
            
            # Update last login
            self.user_collection.update_one(
                {"_id": user["_id"]},
                {"$set": {"last_login": datetime.utcnow(), "updated_at": datetime.utcnow()}}
            )
            
            user = ensure_user_roles(user)
            
            # Log successful login
            self.log_auth_event(
                event_type=AuditEventTypes.LOGIN_SUCCESS,
                user_data=user,
                details={"provider": "local", "method": "local"},
                request=request
            )
            
            logger.info(f"Local authentication successful for user: {user.get('email', 'Unknown')}")
            return UserModel.serialize_user(user)
            
        except Exception as e:
            logger.error(f"Error in local authentication: {e}")
            return None

    def create_local_user(self, email: str, username: str, password: str, name: str = "", request: Optional[Request] = None) -> Optional[Dict[str, Any]]:
        """Create a new local user"""
        try:
            # Check if user already exists (by email or username)
            existing_user = self.user_collection.find_one({
                "$or": [
                    {"email": email},
                    {"username": username}
                ]
            })
            
            if existing_user:
                self.log_auth_event(
                    event_type=AuditEventTypes.REGISTER,
                    email=email,
                    success=False,
                    details={"reason": "user_already_exists", "existing_email": existing_user.get("email")},
                    request=request
                )
                logger.warning(f"Local user creation failed: User already exists - {email} or {username}")
                return None
            
            # Hash password
            password_hash = self.get_password_hash(password)
            
            # Create user document
            user_doc = UserModel.create_local_user(email, username, password_hash, name)
            
            # Insert into database
            result = self.user_collection.insert_one(user_doc)
            created_user = self.user_collection.find_one({"_id": result.inserted_id})
            created_user = ensure_user_roles(created_user)
            
            # Log successful registration
            self.log_auth_event(
                event_type=AuditEventTypes.REGISTER,
                user_data=created_user,
                details={"provider": "local", "username": username},
                request=request
            )
            
            logger.info(f"Created new local user: {created_user.get('email', 'Unknown')}")
            return UserModel.serialize_user(created_user)
            
        except Exception as e:
            logger.error(f"Error creating local user: {e}")
            raise

    def convert_social_to_local_user(self, email: str, password: str, request: Optional[Request] = None) -> Optional[Dict[str, Any]]:
        """Convert a social auth user to local user by adding password"""
        try:
            # Find social user by email
            user = self.user_collection.find_one({
                "email": email,
                "provider": {"$ne": "local"},  # Find non-local users
                "is_active": True
            })
            
            if not user:
                logger.warning(f"Social user not found for email: {email}")
                return None
            
            # Check if user already has a password (already converted)
            if user.get("password_hash"):
                logger.warning(f"User already has password set: {email}")
                return None
            
            # Hash and set password
            password_hash = self.get_password_hash(password)
            
            # Update user to become a local user
            update_data = {
                "password_hash": password_hash,
                "provider": "local",  # Change provider to local
                "updated_at": datetime.utcnow()
            }
            
            result = self.user_collection.update_one(
                {"_id": user["_id"]},
                {"$set": update_data}
            )
        
            if result.modified_count > 0:
                updated_user = self.user_collection.find_one({"_id": user["_id"]})
                updated_user = ensure_user_roles(updated_user)
                
                # Log conversion
                self.log_auth_event(
                    event_type=AuditEventTypes.SOCIAL_TO_LOCAL_CONVERSION,
                    user_data=updated_user,
                    details={"previous_provider": user.get("provider")},
                    request=request
                )
                
                logger.info(f"Converted social user to local user: {email}")
                return UserModel.serialize_user(updated_user)
            
            return None
            
        except Exception as e:
            logger.error(f"Error converting social user to local: {e}")
            return None

    def set_password_for_social_user(self, email: str, password: str, request: Optional[Request] = None) -> Optional[Dict[str, Any]]:
        """Set password for social user without changing provider (hybrid approach)"""
        try:
            # Find social user by email
            user = self.user_collection.find_one({
                "email": email,
                "provider": {"$ne": "local"},  # Find non-local users
                "is_active": True
            })
            
            if not user:
                logger.warning(f"Social user not found for email: {email}")
                return None
            
            # Check if user already has a password
            if user.get("password_hash"):
                logger.warning(f"User already has password set: {email}")
                return None
            
            # Hash and set password
            password_hash = self.get_password_hash(password)
            
            # Update user with password but keep original provider
            update_data = {
                "password_hash": password_hash,
                "updated_at": datetime.utcnow()
            }
            
            result = self.user_collection.update_one(
                {"_id": user["_id"]},
                {"$set": update_data}
            )
            
            if result.modified_count > 0:
                updated_user = self.user_collection.find_one({"_id": user["_id"]})
                updated_user = ensure_user_roles(updated_user)
                
                # Log password addition
                self.log_auth_event(
                    event_type=AuditEventTypes.PASSWORD_ADDED_TO_SOCIAL,
                    user_data=updated_user,
                    details={"previous_provider": user.get("provider")},
                    request=request
                )
                
                logger.info(f"Set password for social user: {email}")
                return UserModel.serialize_user(updated_user)
            
            return None
            
        except Exception as e:
            logger.error(f"Error setting password for social user: {e}")
            return None

    def authenticate_hybrid_user(self, username: str, password: str, request: Optional[Request] = None) -> Optional[Dict[str, Any]]:
        """Authenticate user with email/username and password (supports both local and social users with passwords)"""
        try:
            # Find user by username or email
            user = self.user_collection.find_one({
                "$or": [
                    {"username": username},
                    {"email": username}
                ],
                "is_active": True
            })
            
            if not user:
                self.log_auth_event(
                    event_type=AuditEventTypes.LOGIN_FAILED,
                    email=username,
                    success=False,
                    details={"reason": "user_not_found", "username": username},
                    request=request
                )
                logger.warning(f"Hybrid authentication failed: User not found - {username}")
                return None
            
            # Check if user has password hash
            if not user.get("password_hash"):
                self.log_auth_event(
                    event_type=AuditEventTypes.LOGIN_FAILED,
                    user_data=user,
                    success=False,
                    details={"reason": "no_password_set", "provider": user.get("provider")},
                    request=request
                )
                logger.warning(f"Hybrid authentication failed: No password set for user - {username}")
                return None
            
            # Verify password
            if not self.verify_password(password, user.get("password_hash", "")):
                self.log_auth_event(
                    event_type=AuditEventTypes.LOGIN_FAILED,
                    user_data=user,
                    success=False,
                    details={"reason": "invalid_password", "provider": user.get("provider")},
                    request=request
                )
                logger.warning(f"Hybrid authentication failed: Invalid password for user - {username}")
                return None
            
            # Check for suspicious activity (too many failed attempts)
            failed_attempts = audit_service.get_failed_login_attempts(user.get("email"), hours=1)
            if failed_attempts >= 5:  # More than 5 failed attempts in last hour
                self.log_auth_event(
                    event_type=AuditEventTypes.ACCOUNT_LOCKED,
                    user_data=user,
                    success=False,
                    details={"failed_attempts": failed_attempts, "reason": "suspicious_activity"},
                    request=request
                )
                logger.warning(f"Account locked due to suspicious activity: {user.get('email')}")
                return None
            
            # Update last login
            self.user_collection.update_one(
                {"_id": user["_id"]},
                {"$set": {"last_login": datetime.utcnow(), "updated_at": datetime.utcnow()}}
            )
            
            user = ensure_user_roles(user)
            
            # Log successful login
            self.log_auth_event(
                event_type=AuditEventTypes.LOGIN_SUCCESS,
                user_data=user,
                details={"provider": user.get("provider"), "method": "hybrid"},
                request=request
            )
            
            logger.info(f"Hybrid authentication successful for user: {user.get('email', 'Unknown')}")
            return UserModel.serialize_user(user)
            
        except Exception as e:
            logger.error(f"Error in hybrid authentication: {e}")
            return None

    def change_password(self, user_id: str, current_password: str, new_password: str, request: Optional[Request] = None) -> bool:
        """Change user password"""
        try:
            if not validate_object_id(user_id):
                return False
            
            user = self.user_collection.find_one({"_id": ObjectId(user_id), "is_active": True})
            if not user:
                return False
            
            # Verify current password
            if not self.verify_password(current_password, user.get("password_hash", "")):
                return False
            
            # Hash new password
            new_password_hash = self.get_password_hash(new_password)
            
            # Update password
            result = self.user_collection.update_one(
                {"_id": ObjectId(user_id)},
                {
                    "$set": {
                        "password_hash": new_password_hash,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            success = result.modified_count > 0
            if success:
                # Log password change
                self.log_auth_event(
                    event_type=AuditEventTypes.PASSWORD_CHANGE,
                    user_data=user,
                    request=request
                )
                logger.info(f"Password changed for user: {user_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error changing password: {e}")
            return False

    def reset_password(self, user_id: str, new_password: str, request: Optional[Request] = None) -> bool:
        """Reset user password (admin function)"""
        try:
            if not validate_object_id(user_id):
                return False
            
            # Hash new password
            new_password_hash = self.get_password_hash(new_password)
            
            # Update password
            result = self.user_collection.update_one(
                {"_id": ObjectId(user_id)},
                {
                    "$set": {
                        "password_hash": new_password_hash,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            success = result.modified_count > 0
            if success:
                user = self.user_collection.find_one({"_id": ObjectId(user_id)})
                # Log password reset
                self.log_auth_event(
                    event_type=AuditEventTypes.PASSWORD_RESET_COMPLETE,
                    user_data=user,
                    request=request
                )
                logger.info(f"Password reset for user: {user_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error resetting password: {e}")
            return False

    # Existing methods remain the same...
    def create_or_update_user(self, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create or update user from social auth profile"""
        try:
            provider = profile_data.get("provider")
            provider_id = profile_data.get("id")
            
            if not provider or not provider_id:
                raise ValueError("Provider and provider_id are required")
            
            # Check if user already exists
            existing_user = self.user_collection.find_one({
                "provider": provider,
                "provider_id": provider_id
            })
            
            update_data: Dict[str, Any] = {
                "name": profile_data.get("name", ""),
                "first_name": profile_data.get("first_name", ""),
                "last_name": profile_data.get("last_name", ""),
                "picture": profile_data.get("picture", ""),
                "locale": profile_data.get("locale", ""),
                "last_login": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            }
            
            if existing_user:
                normalized_roles = normalize_roles(
                    profile_data.get("roles") or existing_user.get("roles"),
                    ensure_default=True,
                )
                update_data["roles"] = normalized_roles
                update_data["is_admin"] = "admin" in normalized_roles
                # Update existing user
                self.user_collection.update_one(
                    {"_id": existing_user["_id"]},
                    {"$set": update_data}
                )
                
                updated_user = self.user_collection.find_one({"_id": existing_user["_id"]})
                updated_user = ensure_user_roles(updated_user)
                logger.info(f"Updated user: {updated_user.get('email', 'Unknown')}")
                return UserModel.serialize_user(updated_user)
            else:
                # Create new user
                user_doc = UserModel.create_user(profile_data)
                result = self.user_collection.insert_one(user_doc)
                created_user = self.user_collection.find_one({"_id": result.inserted_id})
                created_user = ensure_user_roles(created_user)
                logger.info(f"Created new user: {created_user.get('email', 'Unknown')}")
                return UserModel.serialize_user(created_user)
                
        except Exception as e:
            logger.error(f"Error in create_or_update_user: {e}")
            raise

    def create_access_token(self, user_data: Dict[str, Any]) -> str:
        """Create JWT access token"""
        try:
            expires_delta = timedelta(minutes=self.access_token_expire_minutes)
            expire = datetime.utcnow() + expires_delta
            
            # Use string user ID for JWT subject
            user_id = str(user_data["_id"]) if "_id" in user_data else user_data.get("id")
            
            if not user_id:
                raise ValueError("User ID is required for token creation")
            
            to_encode = {
                "sub": user_id,
                "email": user_data.get("email", ""),
                "name": user_data.get("name", ""),
                "is_admin": user_data.get("is_admin", False),
                "roles": user_data.get("roles", []),
                "token_type": "access",
                "iat": datetime.utcnow(),
                "exp": expire
            }
            
            encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
            return encoded_jwt
            
        except Exception as e:
            logger.error(f"Error creating access token: {e}")
            raise

    def create_refresh_token(self, user_data: Dict[str, Any]) -> str:
        """Create JWT refresh token"""
        try:
            expires_delta = timedelta(days=self.refresh_token_expire_days)
            expire = datetime.utcnow() + expires_delta
            
            # Use string user ID for JWT subject
            user_id = str(user_data["_id"]) if "_id" in user_data else user_data.get("id")
            
            if not user_id:
                raise ValueError("User ID is required for refresh token creation")
            
            to_encode = {
                "sub": user_id,
                "email": user_data.get("email", ""),
                "token_type": "refresh",
                "iat": datetime.utcnow(),
                "exp": expire
            }
            
            encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
            return encoded_jwt
            
        except Exception as e:
            logger.error(f"Error creating refresh token: {e}")
            raise

    def verify_token(self, token: str, token_type: str = "access") -> Optional[TokenData]:
        """Verify JWT token and return token data"""        
        try:                                                                                                                                                                                                                                                                                                                                                                                                                                            
            if not token:
                return None
                
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            
            # Verify token type
            if payload.get("token_type") != token_type:
                logger.warning(f"Invalid token type: expected {token_type}, got {payload.get('token_type')}")
                return None
                
            user_id: str = payload.get("sub")
            email: str = payload.get("email")
            is_admin: bool = payload.get("is_admin", False)
            roles: List[str] = payload.get("roles", [])
            
            if user_id is None:
                return None
                
            return TokenData(user_id=user_id, email=email, is_admin=is_admin, roles=roles)
            
        except jwt.ExpiredSignatureError:
            logger.error(f"{token_type.capitalize()} token has expired")
            return None
        except jwt.InvalidTokenError as e:
            logger.error(f"Invalid {token_type} token: {e}")
            return None
        except Exception as e:
            logger.error(f"Token verification error: {e}")
            return None

    def refresh_tokens(self, refresh_token: str) -> Optional[Dict[str, Any]]:
        """Refresh access token using refresh token"""
        try:
            # Verify refresh token
            token_data = self.verify_token(refresh_token, "refresh")
            if not token_data:
                return None
            
            # Get user data
            user = self.get_user_by_id(token_data.user_id)
            if not user:
                logger.error(f"User not found for refresh token: {token_data.user_id}")
                return None
            
            # Check if user is active
            if not user.get("is_active", True):
                logger.error(f"Inactive user attempted token refresh: {token_data.user_id}")
                return None
            
            # Create new tokens
            new_access_token = self.create_access_token(user)
            new_refresh_token = self.create_refresh_token(user)
            
            logger.info(f"Tokens refreshed for user: {user.get('email', 'Unknown')}")
            
            return {
                "access_token": new_access_token,
                "refresh_token": new_refresh_token,
                "token_type": "bearer",
                "expires_in": self.access_token_expire_minutes * 60,  # seconds
                "user": user
            }
            
        except Exception as e:
            logger.error(f"Error refreshing tokens: {e}")
            return None

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user by ID"""
        try:
            if not user_id or not ObjectId.is_valid(user_id):
                return None
                
            user = self.user_collection.find_one({"_id": ObjectId(user_id)})
            if not user:
                return None
            user = ensure_user_roles(user)
            return UserModel.serialize_user(user)
        except Exception as e:
            logger.error(f"Error getting user by ID: {e}")
            return None

    def revoke_tokens(self, user_id: str, request: Optional[Request] = None) -> bool:
        """Revoke all tokens for a user (simulated by updating user)"""
        try:
            if not validate_object_id(user_id):
                return False
                
            # In a real implementation, you might want to store revoked tokens
            # or maintain a token version that gets incremented
            result = self.user_collection.update_one(
                {"_id": ObjectId(user_id)},
                {"$set": {"updated_at": datetime.utcnow()}}
            )
            
            if result.modified_count > 0:
                user = self.get_user_by_id(user_id)
                # Log token revocation
                self.log_auth_event(
                    event_type=AuditEventTypes.TOKEN_REVOKED,
                    user_data=user,
                    request=request
                )
                logger.info(f"Tokens revoked for user: {user_id}")
            
            return result.modified_count > 0
            
        except Exception as e:
            logger.error(f"Error revoking tokens: {e}")
            return False

    def list_users(self, limit: int = 100, skip: int = 0) -> List[Dict[str, Any]]:
        """Return paginated user list."""
        cursor = self.user_collection.find().skip(skip).limit(limit)
        users = [ensure_user_roles(user) for user in cursor]
        return [UserModel.serialize_user(user) for user in users]

    def update_user_roles(
        self,
        user_id: str,
        roles: List[str],
        updated_by: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Replace the roles assigned to a user."""
        if not validate_object_id(user_id):
            return None

        normalized_roles = normalize_roles(roles, ensure_default=True)
        return self._persist_roles(ObjectId(user_id), normalized_roles, updated_by)

    def add_role_to_user(
        self,
        user_id: str,
        role: str,
        updated_by: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Append a role to the user (idempotent)."""
        if not validate_object_id(user_id):
            return None

        normalized = normalize_role_name(role)
        if not normalized:
            raise ValueError("Invalid role")

        user = self.user_collection.find_one({"_id": ObjectId(user_id)})
        if not user:
            return None

        roles = normalize_roles(user.get("roles"), ensure_default=True)
        if normalized not in roles:
            roles.append(normalized)

        return self._persist_roles(ObjectId(user_id), roles, updated_by)

    def remove_role_from_user(
        self,
        user_id: str,
        role: str,
        updated_by: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Remove a role from the user; ensures at least default role."""
        if not validate_object_id(user_id):
            return None

        normalized = normalize_role_name(role)
        if not normalized:
            raise ValueError("Invalid role")

        user = self.user_collection.find_one({"_id": ObjectId(user_id)})
        if not user:
            return None

        roles = normalize_roles(user.get("roles"), ensure_default=True)
        roles = [r for r in roles if r != normalized]

        return self._persist_roles(ObjectId(user_id), roles, updated_by)

    def _persist_roles(
        self,
        object_id: ObjectId,
        roles: List[str],
        updated_by: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        """Update roles and keep derived fields in sync."""
        now = datetime.utcnow()
        normalized_roles = normalize_roles(roles, ensure_default=True)
        update_doc: Dict[str, Any] = {
            "roles": normalized_roles,
            "is_admin": "admin" in normalized_roles,
            "updated_at": now,
        }

        if updated_by:
            update_doc["role_updated_by"] = updated_by
            update_doc["role_updated_at"] = now

        result = self.user_collection.update_one(
            {"_id": object_id},
            {"$set": update_doc},
        )

        if result.matched_count == 0:
            return None

        updated_user = self.user_collection.find_one({"_id": object_id})
        updated_user = ensure_user_roles(updated_user)
        return UserModel.serialize_user(updated_user)