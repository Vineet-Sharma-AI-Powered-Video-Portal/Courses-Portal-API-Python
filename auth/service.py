import logging
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List

import jwt
from bson import ObjectId

from auth.models import UserModel, TokenData
from auth.roles import ensure_user_roles, normalize_roles, normalize_role_name
from utils.validation import validate_object_id

logger = logging.getLogger(__name__)

class AuthService:
    def __init__(self, user_collection):
        self.user_collection = user_collection
        self.secret_key = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
        self.algorithm = "HS256"
        self.access_token_expire_minutes = int(os.getenv("JWT_EXPIRE_MINUTES", "30"))
        self.refresh_token_expire_days = int(os.getenv("JWT_REFRESH_EXPIRE_DAYS", "7"))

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
                raise ValueError("User ID io87s required for refresh token creation")
            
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

    def revoke_tokens(self, user_id: str) -> bool:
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