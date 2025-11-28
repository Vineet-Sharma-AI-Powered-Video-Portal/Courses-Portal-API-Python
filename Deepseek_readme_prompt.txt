# Role



## Task

Create readme for Github including UML If the readme.md exist merge with the newly generated content and add "Change log" section mentioning changes with Date as today. 

## Requirements



## Folder Structure

```
.
├── README.md
├── auth/
│   ├── config.py
│   ├── dependencies.py
│   ├── init.py
│   ├── models.py
│   ├── roles.py
│   └── service.py
├── db/
│   └── conn.py
├── docker-compose.yml
├── models/
│   ├── continue_watching.py
│   ├── course.py
│   ├── course_content.py
│   ├── course_section_assets.py
│   └── section_bookmark.py
├── requirements.txt
├── routers/
│   ├── admin.py
│   ├── auth.py
│   ├── continue_watching.py
│   ├── course_contents.py
│   ├── course_section_assets.py
│   ├── courses.py
│   ├── health.py
│   └── section_bookmarks.py
├── schemas/
├── server.py
├── services/
│   ├── continue_watching_service.py
│   ├── course_content_service.py
│   ├── course_section_assets_service.py
│   ├── course_service.py
│   ├── health_service.py
│   └── section_bookmark_service.py
├── social_auth/
│   ├── init.py
│   └── service.py
└── utils/
    ├── device_detection.py
    ├── etag.py
    ├── init.py
    ├── system_info.py
    └── validation.py
```

## Context

### auth/config.py

```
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
```

### auth/dependencies.py

```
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
```

### auth/init.py

```
# auth/__init__.py
# Empty file to make auth a Python package
```

### auth/models.py

```
from typing import Any, Dict, List, Optional
from datetime import datetime
from auth.roles import ensure_user_roles, normalize_roles

class UserModel:
    @staticmethod
    def create_user(profile_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new user document from social auth profile"""
        now = datetime.utcnow()
        
        user = {
            "provider": profile_data.get("provider", ""),
            "provider_id": profile_data.get("id", ""),
            "email": profile_data.get("email", ""),
            "name": profile_data.get("name", ""),
            "first_name": profile_data.get("first_name", ""),
            "last_name": profile_data.get("last_name", ""),
            "picture": profile_data.get("picture", ""),
            "locale": profile_data.get("locale", ""),
            "is_active": True,
            "last_login": now,
            "created_at": now,
            "updated_at": now
        }

        user["roles"] = normalize_roles(profile_data.get("roles"), ensure_default=True)
        user["is_admin"] = "admin" in user["roles"]
        return user
    
    @staticmethod
    def serialize_user(user_doc: Dict[str, Any]) -> Dict[str, Any]:
        """Serialize user document for API response"""
        if not user_doc:
            return None
        
        serialized = ensure_user_roles(user_doc.copy())
        
        # Convert ObjectId to string
        if "_id" in serialized:
            serialized["_id"] = str(serialized["_id"])
        
        # Convert datetime to ISO format strings
        for date_field in ["last_login", "created_at", "updated_at"]:
            if date_field in serialized and isinstance(serialized[date_field], datetime):
                serialized[date_field] = serialized[date_field].isoformat()
        
        # Remove sensitive fields
        serialized.pop("provider_id", None)
        
        return serialized

class TokenData:
    def __init__(self, user_id: str, email: str, is_admin: bool = False, roles: Optional[List[str]] = None):
        self.user_id = user_id
        self.email = email
        self.is_admin = is_admin
        self.roles = roles or []
```

### auth/roles.py

```
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set

DEFAULT_ROLE = "learner"

# Default ordering ensures deterministic role lists
ROLE_ORDER = {
    "learner": 0,
    "moderator": 1,
    "instructor": 2,
    "admin": 3,
}


def _coerce_iterable(roles: Optional[Iterable[str]]) -> List[str]:
    if roles is None:
        return []
    if isinstance(roles, str):
        return [roles]
    return [str(role) for role in roles if role is not None]


def normalize_roles(
    roles: Optional[Iterable[str]],
    *,
    ensure_default: bool = True,
) -> List[str]:
    """
    Normalize role values:
    - Trim whitespace
    - Lower-case values
    - Remove duplicates while preserving a deterministic ordering
    """
    normalized: List[str] = []
    seen: Set[str] = set()

    for role in _coerce_iterable(roles):
        clean = role.strip().lower()
        if not clean:
            continue
        if clean in seen:
            continue
        seen.add(clean)
        normalized.append(clean)

    if ensure_default and not normalized:
        normalized = [DEFAULT_ROLE]

    normalized.sort(key=lambda item: ROLE_ORDER.get(item, len(ROLE_ORDER)))
    return normalized


def ensure_user_roles(user_doc: Dict[str, Any]) -> Dict[str, Any]:
    """Guarantee that a user document always contains normalized roles."""
    roles = normalize_roles(user_doc.get("roles"), ensure_default=True)
    user_doc["roles"] = roles
    # Keep legacy compatibility with `is_admin`
    user_doc["is_admin"] = "admin" in roles
    return user_doc


def normalize_role_name(role: Optional[str]) -> Optional[str]:
    normalized = normalize_roles([role], ensure_default=False)
    return normalized[0] if normalized else None


def user_has_role(user_doc: Dict[str, Any], role: str) -> bool:
    roles = user_doc.get("roles") or []
    return role in roles


def user_has_any_role(user_doc: Dict[str, Any], required_roles: Sequence[str]) -> bool:
    roles = set(user_doc.get("roles") or [])
    required = set(normalize_roles(required_roles, ensure_default=False))
    if not required:
        return True
    if "admin" in roles:
        return True
    return bool(roles.intersection(required))


def user_has_all_roles(user_doc: Dict[str, Any], required_roles: Sequence[str]) -> bool:
    roles = set(user_doc.get("roles") or [])
    required = set(normalize_roles(required_roles, ensure_default=False))
    if not required:
        return True
    if "admin" in roles:
        return True
    return required.issubset(roles)


def has_required_roles(
    user_doc: Dict[str, Any],
    required_roles: Sequence[str],
    *,
    require_all: bool = False,
    allow_admin_override: bool = True,
) -> bool:
    roles = set(user_doc.get("roles") or [])
    required = set(normalize_roles(required_roles, ensure_default=False))

    if not required:
        return True

    if allow_admin_override and "admin" in roles:
        return True

    if require_all:
        return required.issubset(roles)

    return bool(roles.intersection(required))


```

### auth/service.py

```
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
```

### db/conn.py

```
import os
from pymongo import MongoClient
from pymongo.database import Database
import logging

logger = logging.getLogger(__name__)

# Global database connection
_client = None
_database = None

def get_database() -> Database:
    """
    Get MongoDB database connection (synchronous)
    """
    global _client, _database
    
    if _database is not None:
        return _database
    
    mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017')
    db_name = os.getenv('MONGO_DB', 'courseScanner')
    
    try:
        _client = MongoClient(mongo_uri)
        _database = _client[db_name]
        
        # Test connection
        _database.command('ping')
        logger.info(f"Successfully connected to database: {db_name}")
        return _database
    except Exception as e:
        logger.error(f"Error connecting to MongoDB: {e}")
        raise

def close_connection():
    """Close MongoDB connection"""
    global _client
    if _client:
        _client.close()
        logger.info("MongoDB connection closed")
```

### models/continue_watching.py

```
from typing import List, Optional, Dict, Any
from datetime import datetime
from bson import ObjectId

class ContinueWatchingModel:
    @staticmethod
    def create_watch_progress(data: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        """Create a new watch progress document"""
        now = datetime.utcnow()
        user_oid = ObjectId(user_id)
        
        # watch_progress = {
        #     "userId": ObjectId(data["userId"]),
        #     "courseId": ObjectId(data["courseId"]),
        #     "sectionId": ObjectId(data["sectionId"]),
        #     "contentId": ObjectId(data.get("contentId", data["sectionId"])),
        #     "title": data.get("title", ""),
        #     "description": data.get("description", ""),
        #     "thumbnail": data.get("thumbnail", ""),
        #     "currentTime": data.get("currentTime", 0),
        #     "duration": data.get("duration", 0),
        #     "progressPercentage": data.get("progressPercentage", 0),
        #     "lastWatchedAt": now,
        #     "completed": data.get("completed", False),
        #     "isActive": data.get("isActive", True),
        #     # Device information
        #     "deviceInfo": {
        #         "platform": data.get("deviceInfo", {}).get("platform", ""),
        #         "browser": data.get("deviceInfo", {}).get("browser", ""),
        #         "deviceType": data.get("deviceInfo", {}).get("deviceType", ""),
        #         "userAgent": data.get("deviceInfo", {}).get("userAgent", ""),
        #         "ipAddress": data.get("deviceInfo", {}).get("ipAddress", ""),
        #         "screenResolution": data.get("deviceInfo", {}).get("screenResolution", ""),
        #         "isMobile": data.get("deviceInfo", {}).get("isMobile", False),
        #         "isTablet": data.get("deviceInfo", {}).get("isTablet", False),
        #         "isDesktop": data.get("deviceInfo", {}).get("isDesktop", False)
        #     },
        #     "createdAt": now,
        #     "updatedAt": now,
        #     "createdBy": user_oid,
        #     "updatedBy": user_oid
        # }
        
        watch_progress = {
            "userId": ObjectId(data["userId"]),
            "courseId": ObjectId(data["courseId"]),
            "sectionId": ObjectId(data["sectionId"]),
            "contentId": ObjectId(data.get("contentId", data["sectionId"])),
            "courseTitle": data.get("courserTitle", ""),
            "sectionTitle": data.get("sectionTitle", ""),
            "videoTitle": data.get("videoTitle", ""),
            "videoFile": data.get("videoFile", ""),
            "description": data.get("description", ""),
            "thumbnail": data.get("thumbnail", ""),
            "currentTime": data.get("currentTime", 0),
            "duration": data.get("duration", 0),
            "progressPercentage": data.get("progressPercentage", 0),
            "lastWatchedAt": now,
            "completed": data.get("completed", False),
            "isActive": data.get("isActive", True),
            # Device information
            "deviceInfo": {
                "platform": data.get("deviceInfo", {}).get("platform", ""),
                "browser": data.get("deviceInfo", {}).get("browser", ""),
                "deviceType": data.get("deviceInfo", {}).get("deviceType", ""),
                "userAgent": data.get("deviceInfo", {}).get("userAgent", ""),
                "ipAddress": data.get("deviceInfo", {}).get("ipAddress", ""),
                "screenResolution": data.get("deviceInfo", {}).get("screenResolution", ""),
                "isMobile": data.get("deviceInfo", {}).get("isMobile", False),
                "isTablet": data.get("deviceInfo", {}).get("isTablet", False),
                "isDesktop": data.get("deviceInfo", {}).get("isDesktop", False)
            },
            "createdAt": now,
            "updatedAt": now,
            "createdBy": user_oid,
            "updatedBy": user_oid
        }
        return watch_progress
    
    @staticmethod
    def update_watch_progress(data: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        """Create update document for watch progress"""
        update_data = {}
                
        update_fields = [
            "courseTitle", "sectionTitle", "videoTitle", "videoURL", "description", "thumbnail", "currentTime", "duration",
            "progressPercentage", "completed", "isActive"
        ]

        for field in update_fields:
            if field in data:
                update_data[field] = data[field]
        
        # Update device info if provided
        if "deviceInfo" in data:
            update_data["deviceInfo"] = data["deviceInfo"]
        
        # Always update these fields
        update_data["lastWatchedAt"] = datetime.utcnow()
        update_data["updatedAt"] = datetime.utcnow()
        update_data["updatedBy"] = ObjectId(user_id)
        
        return update_data
    
    @staticmethod
    def serialize_watch_progress(progress_doc: Dict[str, Any]) -> Dict[str, Any]:
        """Serialize watch progress document for API response"""
        if not progress_doc:
            return None
        
        serialized = progress_doc.copy()
        
        # Convert ObjectId to string
        id_fields = ["_id", "userId", "courseId", "sectionId", "contentId", "createdBy", "updatedBy"]
        for field in id_fields:
            if field in serialized and isinstance(serialized[field], ObjectId):
                serialized[field] = str(serialized[field])
        
        # Convert datetime to ISO format strings
        for date_field in ["createdAt", "updatedAt", "lastWatchedAt"]:
            if date_field in serialized and isinstance(serialized[date_field], datetime):
                serialized[date_field] = serialized[date_field].isoformat()
        
        return serialized
    
    @staticmethod
    def serialize_watch_progress_list(progress_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Serialize list of watch progress documents"""
        return [ContinueWatchingModel.serialize_watch_progress(progress) for progress in progress_list if progress]
```

### models/course_content.py

```
from typing import List, Dict, Any
from datetime import datetime
from bson import ObjectId

class CourseContentModel:
    @staticmethod
    def create_content(data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new course content document with proper structure"""
        now = datetime.utcnow()
        
        content = {
            "courseTitle": data["courseTitle"],
            "title": data["title"],
            "section": data["section"],
            "videoFilename": data["videoFilename"],
            "fileSizeBytes": data["fileSizeBytes"],
            "lessonDescription": data.get("lessonDescription", ""),
            "lessonCount": data["lessonCount"],
            "lessonImg": data.get("lessonImg", ""),
            "topicThumb": data.get("topicThumb", ""),
            "lessonTranscript": data.get("lessonTranscript", ""),
            "sectionDocs": data.get("sectionDocs", 0),
            "sectionPDF": data.get("sectionPDF", 0),
            "sectionAssets": data.get("sectionAssets", 0),
            "isYouTube": data.get("isYouTube", False),
            "youTubePlayListURL": data.get("youTubePlayListURL", ""),
            "youTubeURL": data.get("youTubeURL", ""),
            "courseId": ObjectId(data["courseId"]),
            "createdAt": now,
            "updatedAt": now
        }
        
        return content
    
    @staticmethod
    def update_content(data: Dict[str, Any]) -> Dict[str, Any]:
        """Create update document for course content"""
        update_data = {}
        
        update_fields = [
            "courseTitle", "title", "section", "videoFilename", "fileSizeBytes",
            "lessonDescription", "lessonCount", "lessonImg", "topicThumb",
            "lessonTranscript", "sectionDocs", "sectionPDF", "sectionAssets",
            "isYouTube", "youTubePlayListURL", "youTubeURL"
        ]
        
        for field in update_fields:
            if field in data:
                update_data[field] = data[field]
        
        if "courseId" in data:
            update_data["courseId"] = ObjectId(data["courseId"])
        
        if update_data:
            update_data["updatedAt"] = datetime.utcnow()
        
        return update_data
    
    @staticmethod
    def serialize_content(content_doc: Dict[str, Any]) -> Dict[str, Any]:
        """Serialize course content document for API response"""
        if not content_doc:
            return None
        
        serialized = content_doc.copy()
        
        # Convert ObjectId to string
        for id_field in ["_id", "courseId"]:
            if id_field in serialized and isinstance(serialized[id_field], ObjectId):
                serialized[id_field] = str(serialized[id_field])
        
        # Convert datetime to ISO format strings
        for date_field in ["createdAt", "updatedAt"]:
            if date_field in serialized and isinstance(serialized[date_field], datetime):
                serialized[date_field] = serialized[date_field].isoformat()
        
        return serialized
    
    @staticmethod
    def serialize_content_list(contents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Serialize list of course content documents"""
        return [CourseContentModel.serialize_content(content) for content in contents if content]
```

### models/course_section_assets.py

```
from typing import List, Dict, Any
from datetime import datetime
from bson import ObjectId

class CourseSectionAssetsModel:
    @staticmethod
    def create_assets(data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new course section assets document with proper structure"""
        now = datetime.utcnow()
        
        assets = {
            "sectionFolder": data["sectionFolder"],
            "sectionDocs": data.get("sectionDocs", []),
            "sectionPDF": data.get("sectionPDF", []),
            "sectionAssets": data.get("sectionAssets", []),
            "courseId": ObjectId(data["courseId"]),
            "createdAt": now,
            "updatedAt": now
        }
        
        return assets
    
    @staticmethod
    def update_assets(data: Dict[str, Any]) -> Dict[str, Any]:
        """Create update document for course section assets"""
        update_data = {}
        
        update_fields = ["sectionFolder", "sectionDocs", "sectionPDF", "sectionAssets"]
        
        for field in update_fields:
            if field in data:
                update_data[field] = data[field]
        
        if "courseId" in data:
            update_data["courseId"] = ObjectId(data["courseId"])
        
        if update_data:
            update_data["updatedAt"] = datetime.utcnow()
        
        return update_data
    
    @staticmethod
    def serialize_assets(assets_doc: Dict[str, Any]) -> Dict[str, Any]:
        """Serialize course section assets document for API response"""
        if not assets_doc:
            return None
        
        serialized = assets_doc.copy()
        
        # Convert ObjectId to string
        for id_field in ["_id", "courseId"]:
            if id_field in serialized and isinstance(serialized[id_field], ObjectId):
                serialized[id_field] = str(serialized[id_field])
        
        # Convert datetime to ISO format strings
        for date_field in ["createdAt", "updatedAt"]:
            if date_field in serialized and isinstance(serialized[date_field], datetime):
                serialized[date_field] = serialized[date_field].isoformat()
        
        return serialized
    
    @staticmethod
    def serialize_assets_list(assets_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Serialize list of course section assets documents"""
        return [CourseSectionAssetsModel.serialize_assets(assets) for assets in assets_list if assets]
```

### models/course.py

```
from typing import List, Dict, Any
from datetime import datetime
from bson import ObjectId

class CourseModel:
    @staticmethod
    def create_course(data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new course document with proper structure"""
        now = datetime.utcnow()
        
        course = {
            "key": data["key"],
            "title": data["title"],
            "folderName": data["folderName"],
            "sizeBytes": data["sizeBytes"],
            "courseDescription": data.get("courseDescription", ""),
            "courseDescriptionQandA": data.get("courseDescriptionQandA", ""),
            "courseImg": data.get("courseImg", ""),
            "courseThumb": data.get("courseThumb", ""),
            "sectionCount": data["sectionCount"],
            "totalVideos": data["totalVideos"],
            "isYouTube": data.get("isYouTube", False),
            "youTubePlayListURL": data.get("youTubePlayListURL", ""),
            "courseAssets": data.get("courseAssets", []),
            "createdAt": now,
            "updatedAt": now
        }
        
        return course
    
    @staticmethod
    def update_course(data: Dict[str, Any]) -> Dict[str, Any]:
        """Create update document for course"""
        update_data = {}
        
        update_fields = [
            "key", "title", "folderName", "sizeBytes", "courseDescription",
            "courseDescriptionQandA", "courseImg", "courseThumb", "sectionCount",
            "totalVideos", "isYouTube", "youTubePlayListURL", "courseAssets"
        ]
        
        for field in update_fields:
            if field in data:
                update_data[field] = data[field]
        
        if update_data:
            update_data["updatedAt"] = datetime.utcnow()
        
        return update_data
    
    @staticmethod
    def serialize_course(course_doc: Dict[str, Any]) -> Dict[str, Any]:
        """Serialize course document for API response"""
        if not course_doc:
            return None
        
        serialized = course_doc.copy()
        
        # Convert ObjectId to string
        if "_id" in serialized:
            serialized["_id"] = str(serialized["_id"])
        
        # Convert datetime to ISO format strings
        for date_field in ["createdAt", "updatedAt"]:
            if date_field in serialized and isinstance(serialized[date_field], datetime):
                serialized[date_field] = serialized[date_field].isoformat()
        
        return serialized
    
    @staticmethod
    def serialize_course_list(courses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Serialize list of course documents"""
        return [CourseModel.serialize_course(course) for course in courses if course]
```

### models/section_bookmark.py

```
from typing import List, Optional, Dict, Any
from datetime import datetime
from bson import ObjectId

class SectionBookmarkModel:
    @staticmethod
    def create_bookmark(data: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        """Create a new bookmark document"""
        now = datetime.utcnow()
        user_oid = ObjectId(user_id)
        
        bookmark = {
            "userId": ObjectId(data["userId"]),
            "courseId": ObjectId(data["courseId"]),
            "sectionId": ObjectId(data["sectionId"]),
            "contentId": ObjectId(data.get("contentId", data["sectionId"])),  # Default to sectionId if not provided
            "title": data.get("title", ""),
            "notes": data.get("notes", ""),
            "tags": data.get("tags", []),
            "position": data.get("position", 0),
            "isActive": data.get("isActive", True),
            "createdAt": now,
            "updatedAt": now,
            "createdBy": user_oid,
            "updatedBy": user_oid
        }
        
        return bookmark
    
    @staticmethod
    def update_bookmark(data: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        """Create update document for bookmark"""
        update_data = {}
        
        update_fields = [
            "title", "notes", "tags", "position", "isActive"
        ]
        
        for field in update_fields:
            if field in data:
                update_data[field] = data[field]
        
        # Always update these fields
        update_data["updatedAt"] = datetime.utcnow()
        update_data["updatedBy"] = ObjectId(user_id)
        
        return update_data
    
    @staticmethod
    def serialize_bookmark(bookmark_doc: Dict[str, Any]) -> Dict[str, Any]:
        """Serialize bookmark document for API response"""
        if not bookmark_doc:
            return None
        
        serialized = bookmark_doc.copy()
        
        # Convert ObjectId to string
        id_fields = ["_id", "userId", "courseId", "sectionId", "contentId", "createdBy", "updatedBy"]
        for field in id_fields:
            if field in serialized and isinstance(serialized[field], ObjectId):
                serialized[field] = str(serialized[field])
        
        # Convert datetime to ISO format strings
        for date_field in ["createdAt", "updatedAt"]:
            if date_field in serialized and isinstance(serialized[date_field], datetime):
                serialized[date_field] = serialized[date_field].isoformat()
        
        return serialized
    
    @staticmethod
    def serialize_bookmark_list(bookmarks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Serialize list of bookmark documents"""
        return [SectionBookmarkModel.serialize_bookmark(bookmark) for bookmark in bookmarks if bookmark]
```

### routers/admin.py

```
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from auth.dependencies import get_auth_service, get_current_admin_user
from services.course_service import CourseService
from db.conn import get_database

router = APIRouter()

def get_course_service():
    db = get_database()
    collection = db["courses"]
    return CourseService(collection)

class RoleUpdatePayload(BaseModel):
    roles: List[str] = Field(..., min_length=1, description="List of roles to assign")


@router.delete("/admin/courses/{course_id}")
async def admin_delete_course(
    course_id: str,
    service: CourseService = Depends(get_course_service),
    _admin_user: dict = Depends(get_current_admin_user)
):
    """Admin-only endpoint to delete courses"""
    deleted = service.delete_course(course_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Course not found")
    return {"message": "Course deleted by admin"}

@router.get("/admin/users", response_model=List[Dict[str, Any]])
async def get_all_users(
    limit: int = Query(100, ge=1, le=500),
    skip: int = Query(0, ge=0),
    auth_service = Depends(get_auth_service),
    _admin_user: dict = Depends(get_current_admin_user),
):
    """Admin-only endpoint to get all users"""
    return auth_service.list_users(limit=limit, skip=skip)


@router.get("/admin/users/{user_id}", response_model=Dict[str, Any])
async def get_user_details(
    user_id: str,
    auth_service = Depends(get_auth_service),
    _admin_user: dict = Depends(get_current_admin_user),
):
    """Retrieve user details including roles."""
    user = auth_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.put("/admin/users/{user_id}/roles", response_model=Dict[str, Any])
async def replace_user_roles(
    user_id: str,
    payload: RoleUpdatePayload,
    auth_service = Depends(get_auth_service),
    admin_user: dict = Depends(get_current_admin_user),
):
    """Replace the roles on a user."""
    updated_user = auth_service.update_user_roles(
        user_id,
        payload.roles,
        updated_by=admin_user.get("_id"),
    )
    if not updated_user:
        raise HTTPException(status_code=404, detail="User not found or invalid user ID")
    return updated_user


@router.post("/admin/users/{user_id}/roles/{role}", response_model=Dict[str, Any])
async def add_user_role(
    user_id: str,
    role: str,
    auth_service = Depends(get_auth_service),
    admin_user: dict = Depends(get_current_admin_user),
):
    """Add a single role to a user."""
    try:
        updated_user = auth_service.add_role_to_user(
            user_id,
            role,
            updated_by=admin_user.get("_id"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not updated_user:
        raise HTTPException(status_code=404, detail="User not found or invalid user ID")
    return updated_user


@router.delete("/admin/users/{user_id}/roles/{role}", response_model=Dict[str, Any])
async def remove_user_role(
    user_id: str,
    role: str,
    auth_service = Depends(get_auth_service),
    admin_user: dict = Depends(get_current_admin_user),
):
    """Remove a role from a user."""
    try:
        updated_user = auth_service.remove_role_from_user(
            user_id,
            role,
            updated_by=admin_user.get("_id"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not updated_user:
        raise HTTPException(status_code=404, detail="User not found or invalid user ID")
    return updated_user
```

### routers/auth.py

```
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
```

### routers/continue_watching.py

```
from fastapi import APIRouter, HTTPException, Depends, Query, Header, Response, Request
from typing import List, Dict, Any, Optional
import logging

from db.conn import get_database
from services.continue_watching_service import ContinueWatchingService
from auth.dependencies import require_roles
from auth.roles import user_has_role
from utils.validation import validate_object_id

logger = logging.getLogger(__name__)

router = APIRouter()

learner_access = require_roles(["learner"])
admin_access = require_roles(["admin"], allow_admin_override=False)

def get_continue_watching_service():
    db = get_database()
    collection = db["continueWatching"]
    return ContinueWatchingService(collection)

@router.get("/continue-watching", response_model=List[Dict[str, Any]])
async def get_continue_watching(
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    limit: int = Query(20, ge=1, le=50, description="Number of items to return"),
    include_completed: bool = Query(False, description="Include completed content"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get continue watching items for a user"""
    try:
        # If user_id is provided and current user is admin, use provided user_id
        # Otherwise, use current user's ID
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        return service.get_user_continue_watching(
            user_id=target_user_id,
            limit=limit,
            include_completed=include_completed
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving continue watching: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/continue-watching/user/{user_id}", response_model=List[Dict[str, Any]])
async def get_continue_watching_by_user(
    user_id: str,
    limit: int = Query(20, ge=1, le=50, description="Number of items to return"),
    include_completed: bool = Query(False, description="Include completed content"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get continue watching items for a specific user (admin only)"""
    try:
        # Check if current user is admin or requesting their own data
        if user_id != current_user["_id"] and not user_has_role(current_user, "admin"):
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        
        if not validate_object_id(user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        return service.get_user_continue_watching(
            user_id=user_id,
            limit=limit,
            include_completed=include_completed
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving continue watching for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/continue-watching/content/{content_id}", response_model=Dict[str, Any])
async def get_content_progress(
    content_id: str,
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get watch progress for specific content"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id) or not validate_object_id(content_id):
            raise HTTPException(status_code=400, detail="Invalid ID format")
        
        progress = service.get_watch_progress_by_content(target_user_id, content_id)
        
        if not progress:
            raise HTTPException(status_code=404, detail="No watch progress found for this content")
        
        return progress
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving content progress: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/users/{user_id}/continue-watching/content/{content_id}", response_model=Dict[str, Any])
async def get_user_content_progress(
    user_id: str,
    content_id: str,
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get watch progress for specific content of a user (admin only)"""
    try:
        # Check if current user is admin or requesting their own data
        if user_id != current_user["_id"] and not user_has_role(current_user, "admin"):
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        
        if not validate_object_id(user_id) or not validate_object_id(content_id):
            raise HTTPException(status_code=400, detail="Invalid ID format")
        
        progress = service.get_watch_progress_by_content(user_id, content_id)
        
        if not progress:
            raise HTTPException(status_code=404, detail="No watch progress found for this content")
        
        return progress
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving user content progress: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/continue-watching", response_model=Dict[str, Any])
async def upsert_watch_progress(
    progress_data: Dict[str, Any],
    request: Request,
    response: Response,
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Create or update watch progress"""
    try:
        # Determine target user ID
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        # Override userId in progress_data with target user ID
        progress_data["userId"] = target_user_id
        
        # Automatically capture device information if not provided
        if "deviceInfo" not in progress_data:
            try:
                from utils.device_detection import DeviceDetection
                progress_data["deviceInfo"] = DeviceDetection.detect_device_info(request)
            except ImportError:
                # Fallback if device detection is not available
                progress_data["deviceInfo"] = {
                    "platform": "Unknown",
                    "browser": "Unknown",
                    "deviceType": "Unknown",
                    "userAgent": request.headers.get("user-agent", ""),
                    "ipAddress": request.client.host if request.client else "unknown",
                    "isMobile": False,
                    "isTablet": False,
                    "isDesktop": True
                }
        
        progress = service.upsert_watch_progress(progress_data, target_user_id)
        
        # Generate and add ETag for the resource
        progress_with_etag, etag = service.get_watch_progress_with_etag(progress["_id"], target_user_id)
        if etag:
            response.headers["ETag"] = etag
            response.headers["Location"] = f"/api/v1/continue-watching/{progress['_id']}"
            response.status_code = 200
        
        return progress
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error upserting watch progress: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/users/{user_id}/continue-watching", response_model=Dict[str, Any])
async def upsert_watch_progress_for_user(
    user_id: str,
    progress_data: Dict[str, Any],
    response: Response,
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Create or update watch progress for a specific user (admin only)"""
    try:
        if not validate_object_id(user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        # Override userId in progress_data with target user ID
        progress_data["userId"] = user_id
        
        progress = service.upsert_watch_progress(progress_data, user_id)
        
        # Generate and add ETag for the resource
        progress_with_etag, etag = service.get_watch_progress_with_etag(progress["_id"], user_id)
        if etag:
            response.headers["ETag"] = etag
            response.headers["Location"] = f"/api/v1/continue-watching/{progress['_id']}"
            response.status_code = 200
        
        return progress
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error upserting watch progress for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.put("/continue-watching/{progress_id}", response_model=Dict[str, Any])
async def update_watch_progress(
    progress_id: str,
    progress_data: Dict[str, Any],
    response: Response,
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Update watch progress"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(progress_id) or not validate_object_id(target_user_id):
            raise HTTPException(status_code=400, detail="Invalid ID format")
        
        updated_progress, etag_match = service.update_watch_progress(
            progress_id, progress_data, target_user_id, if_match
        )
        
        if not etag_match:
            raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
        
        if not updated_progress:
            raise HTTPException(status_code=404, detail="Watch progress not found")
        
        # Generate new ETag for updated resource
        _, new_etag = service.get_watch_progress_with_etag(progress_id, target_user_id)
        if new_etag:
            response.headers["ETag"] = new_etag
        
        return updated_progress
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error updating watch progress: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/continue-watching/content/{content_id}/complete")
async def mark_content_completed(
    content_id: str,
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Mark content as completed"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id) or not validate_object_id(content_id):
            raise HTTPException(status_code=400, detail="Invalid ID format")
        
        progress = service.mark_as_completed(content_id, target_user_id)
        
        if not progress:
            raise HTTPException(status_code=404, detail="Watch progress not found for this content")
        
        return {"message": "Content marked as completed", "progress": progress}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error marking content as completed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/users/{user_id}/continue-watching/content/{content_id}/complete")
async def mark_user_content_completed(
    user_id: str,
    content_id: str,
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Mark content as completed for a specific user (admin only)"""
    try:
        if not validate_object_id(user_id) or not validate_object_id(content_id):
            raise HTTPException(status_code=400, detail="Invalid ID format")
        
        progress = service.mark_as_completed(content_id, user_id)
        
        if not progress:
            raise HTTPException(status_code=404, detail="Watch progress not found for this content")
        
        return {"message": "Content marked as completed", "progress": progress}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error marking user content as completed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/continue-watching/content/{content_id}/reset")
async def reset_content_progress(
    content_id: str,
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Reset watch progress for content"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id) or not validate_object_id(content_id):
            raise HTTPException(status_code=400, detail="Invalid ID format")
        
        progress = service.reset_progress(content_id, target_user_id)
        
        if not progress:
            raise HTTPException(status_code=404, detail="Watch progress not found for this content")
        
        return {"message": "Progress reset successfully", "progress": progress}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resetting content progress: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/continue-watching/completed", response_model=List[Dict[str, Any]])
async def get_recently_completed(
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    limit: int = Query(10, ge=1, le=50),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get recently completed content"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        return service.get_recently_completed(target_user_id, limit)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving recently completed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/continue-watching/stats", response_model=Dict[str, Any])
async def get_watch_statistics(
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get watch statistics for a user"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        stats = service.get_watch_statistics(target_user_id)
        return stats
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving watch statistics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/users/{user_id}/continue-watching/stats", response_model=Dict[str, Any])
async def get_user_watch_statistics(
    user_id: str,
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Get watch statistics for a specific user (admin only)"""
    try:
        if not validate_object_id(user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        stats = service.get_watch_statistics(user_id)
        return stats
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving user watch statistics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/continue-watching/cleanup")
async def cleanup_old_progress(
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    days_old: int = Query(90, ge=30, le=365, description="Clean up progress older than X days"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Clean up old watch progress records"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        cleaned_count = service.cleanup_old_progress(target_user_id, days_old)
        
        return {"message": f"Cleaned up {cleaned_count} old watch progress records"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cleaning up old progress: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Device-related endpoints
@router.get("/continue-watching/device/stats", response_model=Dict[str, Any])
async def get_device_statistics(
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get device usage statistics for a user"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        stats = service.get_device_statistics(target_user_id)
        return stats
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving device statistics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/continue-watching/device/filter", response_model=List[Dict[str, Any]])
async def get_progress_by_device(
    device_type: Optional[str] = Query(None, description="Filter by device type"),
    platform: Optional[str] = Query(None, description="Filter by platform"),
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    limit: int = Query(20, ge=1, le=100),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get watch progress filtered by device information"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        return service.get_watch_progress_by_device(
            user_id=target_user_id,
            device_type=device_type,
            platform=platform,
            limit=limit
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving progress by device: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/continue-watching/device/migrate")
async def migrate_device_progress(
    migration_data: Dict[str, Any],
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Migrate progress from one device to another"""
    try:
        user_id = current_user["_id"]
        
        old_device_info = migration_data.get("oldDeviceInfo", {})
        new_device_info = migration_data.get("newDeviceInfo", {})
        
        if not old_device_info or not new_device_info:
            raise HTTPException(status_code=400, detail="Both old and new device info are required")
        
        result = service.migrate_progress_to_new_device(user_id, old_device_info, new_device_info)
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error migrating device progress: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Admin-only endpoints
@router.get("/admin/continue-watching", response_model=List[Dict[str, Any]])
async def get_all_continue_watching(
    limit: int = Query(100, ge=1, le=1000),
    skip: int = Query(0, ge=0),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Get all continue watching items (admin only)"""
    try:
        return service.get_all_continue_watching(limit=limit, skip=skip)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving all continue watching: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/admin/continue-watching/course/{course_id}", response_model=List[Dict[str, Any]])
async def get_continue_watching_by_course(
    course_id: str,
    limit: int = Query(100, ge=1, le=1000),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Get continue watching items for a course (admin only)"""
    try:
        if not validate_object_id(course_id):
            raise HTTPException(status_code=400, detail="Invalid course ID format")
        
        return service.get_continue_watching_by_course(course_id, limit)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving course continue watching: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/admin/continue-watching/activity/recent", response_model=List[Dict[str, Any]])
async def get_recent_activity(
    hours: int = Query(24, ge=1, le=168, description="Hours to look back"),
    limit: int = Query(100, ge=1, le=1000),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Get recent watch activity (admin only)"""
    try:
        return service.get_recent_activity(hours=hours, limit=limit)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving recent activity: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/admin/continue-watching/bulk-update")
async def bulk_update_progress(
    updates: List[Dict[str, Any]],
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Bulk update watch progress (admin only)"""
    try:
        results = service.bulk_update_progress(updates)
        return results
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in bulk update: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/admin/continue-watching/devices/popular", response_model=List[Dict[str, Any]])
async def get_popular_devices(
    limit: int = Query(10, ge=1, le=50),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Get most popular devices across platform (admin only)"""
    try:
        return service.get_popular_devices_across_platform(limit=limit)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving popular devices: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
```

### routers/course_contents.py

```
from fastapi import APIRouter, HTTPException, Depends, Query, Header, Response
from typing import List, Dict, Any, Optional

from db.conn import get_database
from services.course_content_service import CourseContentService
from auth.config import get_optional_user

router = APIRouter()

def get_course_content_service():
    db = get_database()
    collection = db["courseContent"]
    return CourseContentService(collection)

@router.get("/course-contents", response_model=List[Dict[str, Any]])
async def get_course_contents(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    fields: str = Query(None, description="Comma-separated list of fields to include/exclude. Use '-' to exclude fields"),
    preset: str = Query(None, description="Field preset: minimal, basic, transcript, list, search_results, full"),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    # Determine which fields to return
    field_list = _parse_fields_parameter(fields, preset, service)
    
    return service.get_all_contents(skip=skip, limit=limit, fields=field_list)

@router.get("/course-contents/{content_id}", response_model=Dict[str, Any])
async def get_course_content(
    content_id: str,
    response: Response,
    fields: str = Query(None, description="Comma-separated list of fields to include/exclude"),
    preset: str = Query(None, description="Field preset: minimal, basic, transcript, list, search_results, full"),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    # Determine which fields to return
    field_list = _parse_fields_parameter(fields, preset, service)
    
    content, etag = service.get_content_with_etag(content_id, field_list)
    if not content:
        raise HTTPException(status_code=404, detail="Course content not found")
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return content

@router.head("/course-contents/{content_id}")
async def head_course_content(
    content_id: str,
    response: Response,
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    """HEAD request to get course content metadata including ETag"""
    content, etag = service.get_content_with_etag(content_id)
    if not content:
        raise HTTPException(status_code=404, detail="Course content not found")
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return Response(headers=dict(response.headers))

@router.get("/courses/{course_id}/contents", response_model=List[Dict[str, Any]])
async def get_contents_by_course(
    course_id: str,
    fields: str = Query(None, description="Comma-separated list of fields to include/exclude"),
    preset: str = Query(None, description="Field preset: minimal, basic, transcript, list, search_results, full"),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    # Determine which fields to return
    field_list = _parse_fields_parameter(fields, preset, service)
    
    return service.get_contents_by_course(course_id, field_list)

@router.get("/course-contents/search/transcript", response_model=List[Dict[str, Any]])
async def search_in_transcript(
    keywords: str = Query(..., description="Comma-separated keywords to search in lessonTranscript"),
    course_id: Optional[str] = Query(None, description="Filter by course ID"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    fields: str = Query(None, description="Comma-separated list of fields to include/exclude"),
    preset: str = Query("search_results", description="Field preset: minimal, basic, transcript, list, search_results, full"),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    """
    Search for multiple keywords in lessonTranscript field
    - Keywords are comma-separated
    - All keywords must be present in the transcript (AND logic)
    - Case-insensitive partial matches
    """
    try:
        # Split keywords by comma and clean them
        keyword_list = [kw.strip() for kw in keywords.split(",") if kw.strip()]
        
        if not keyword_list:
            raise HTTPException(status_code=400, detail="At least one valid keyword is required")
        
        # Determine which fields to return
        field_list = _parse_fields_parameter(fields, preset, service)
        
        results = service.search_in_transcript(
            keywords=keyword_list,
            course_id=course_id,
            skip=skip,
            limit=limit,
            fields=field_list
        )
        
        return results
        
    except Exception as e:
        logger.error(f"Error in transcript search: {e}")
        raise HTTPException(status_code=500, detail="Search failed")

@router.get("/course-contents/search/multi-field", response_model=List[Dict[str, Any]])
async def search_in_multiple_fields(
    query: str = Query(..., description="Search query string"),
    search_fields: str = Query("title,section,lessonDescription,lessonTranscript", 
                              description="Comma-separated fields to search in"),
    return_fields: str = Query(None, description="Comma-separated fields to return in results"),
    course_id: Optional[str] = Query(None, description="Filter by course ID"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    preset: str = Query("search_results", description="Field preset: minimal, basic, transcript, list, search_results, full"),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    """
    Search for query string in multiple fields
    - Search in specified fields (comma-separated)
    - Case-insensitive partial matches
    - OR logic across fields
    """
    try:
        if not query or not query.strip():
            raise HTTPException(status_code=400, detail="Search query is required")
        
        # Parse search fields
        search_field_list = [field.strip() for field in search_fields.split(",") if field.strip()]
        
        if not search_field_list:
            raise HTTPException(status_code=400, detail="At least one search field is required")
        
        # Determine which fields to return
        field_list = _parse_fields_parameter(return_fields, preset, service)
        
        results = service.search_in_multiple_fields(
            query=query.strip(),
            search_fields=search_field_list,
            course_id=course_id,
            skip=skip,
            limit=limit,
            return_fields=field_list
        )
        
        return results
        
    except Exception as e:
        logger.error(f"Error in multi-field search: {e}")
        raise HTTPException(status_code=500, detail="Search failed")

@router.post("/course-contents/search/advanced", response_model=List[Dict[str, Any]])
async def advanced_search(
    search_criteria: Dict[str, Any],
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    fields: str = Query(None, description="Comma-separated list of fields to include/exclude"),
    preset: str = Query("search_results", description="Field preset: minimal, basic, transcript, list, search_results, full"),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    """
    Advanced search with multiple criteria
    Expected fields in search_criteria:
    - transcript_keywords: string or list of strings
    - course_id: string
    - section: string
    - title: string
    - min_file_size: integer
    - max_file_size: integer
    """
    try:
        # Determine which fields to return
        field_list = _parse_fields_parameter(fields, preset, service)
        
        results = service.advanced_search(
            search_criteria=search_criteria,
            skip=skip,
            limit=limit,
            fields=field_list
        )
        
        return results
        
    except Exception as e:
        logger.error(f"Error in advanced search: {e}")
        raise HTTPException(status_code=500, detail="Advanced search failed")

@router.get("/course-contents/fields/presets")
async def get_field_presets(
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    """
    Get available field presets
    """
    return {
        "presets": list(service.FIELD_PRESETS.keys()),
        "default_fields": ["_id", "title", "section", "courseTitle", "videoFilename", "fileSizeBytes", "lessonCount"]
    }

def _parse_fields_parameter(fields: str, preset: str, service: CourseContentService) -> List[str]:
    """
    Parse fields parameter and preset to determine which fields to return
    """
    # Use preset if provided
    if preset:
        preset_fields = service.get_field_preset(preset)
        if preset_fields is not None:
            return preset_fields
    
    # Parse fields parameter if provided
    if fields:
        return [field.strip() for field in fields.split(",") if field.strip()]
    
    # Return None (all fields) if neither preset nor fields specified
    return None
```

### routers/course_section_assets.py

```
from fastapi import APIRouter, HTTPException, Depends, Query, Header, Response
from typing import List, Dict, Any, Optional

from db.conn import get_database
from services.course_section_assets_service import CourseSectionAssetsService
from auth.config import get_optional_user
from utils.etag import generate_etag, verify_if_none_match

router = APIRouter()

def get_course_section_assets_service():
    db = get_database()
    collection = db["courseSectionAssets"]
    return CourseSectionAssetsService(collection)

@router.get("/course-section-assets", response_model=List[Dict[str, Any]])
async def get_course_section_assets(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    return service.get_all_assets(skip=skip, limit=limit)

@router.get("/course-section-assets/{assets_id}", response_model=Dict[str, Any])
async def get_course_section_assets_by_id(
    assets_id: str,
    response: Response,
    if_none_match: Optional[str] = Header(None, alias="If-None-Match"),
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    assets, etag = service.get_assets_with_etag(assets_id)
    if not assets:
        raise HTTPException(status_code=404, detail="Course section assets not found")
    
    # Check If-None-Match for conditional GET
    if if_none_match and verify_if_none_match(assets, if_none_match):
        response.status_code = 304  # Not Modified
        return Response(content=None, status_code=304)
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return assets

@router.head("/course-section-assets/{assets_id}")
async def head_course_section_assets(
    assets_id: str,
    response: Response,
    if_none_match: Optional[str] = Header(None, alias="If-None-Match"),
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    """HEAD request to get course section assets metadata including ETag"""
    assets, etag = service.get_assets_with_etag(assets_id)
    if not assets:
        raise HTTPException(status_code=404, detail="Course section assets not found")
    
    # Check If-None-Match for conditional HEAD
    if if_none_match and verify_if_none_match(assets, if_none_match):
        response.status_code = 304  # Not Modified
        return Response(content=None, status_code=304)
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return Response(headers=dict(response.headers))

# ... rest of the course_section_assets router remains the same

@router.get("/courses/{course_id}/section-assets", response_model=List[Dict[str, Any]])
async def get_section_assets_by_course(
    course_id: str,
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    return service.get_assets_by_course(course_id)

@router.post("/course-section-assets", response_model=Dict[str, Any])
async def create_course_section_assets(
    assets_data: Dict[str, Any],
    response: Response,
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    try:
        assets = service.create_assets(assets_data)
        
        # Generate and add ETag for the newly created resource
        assets_with_etag, etag = service.get_assets_with_etag(str(assets["_id"]))
        if etag:
            response.headers["ETag"] = etag
            response.headers["Location"] = f"/api/v1/course-section-assets/{assets['_id']}"
            response.status_code = 201  # Created
        
        return assets
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/course-section-assets/{assets_id}", response_model=Dict[str, Any])
async def update_course_section_assets(
    assets_id: str,
    assets_data: Dict[str, Any],
    response: Response,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    try:
        if if_match:
            # Atomic update with ETag verification
            updated_assets = service.atomic_update_assets(assets_id, assets_data, if_match)
            if not updated_assets:
                raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
        else:
            # Regular update without ETag verification
            updated_assets, _ = service.update_assets(assets_id, assets_data)
        
        if not updated_assets:
            raise HTTPException(status_code=404, detail="Course section assets not found")
        
        # Generate new ETag for updated resource
        _, new_etag = service.get_assets_with_etag(assets_id)
        if new_etag:
            response.headers["ETag"] = new_etag
        
        return updated_assets
        
    except ValueError as e:
        if "ETag mismatch" in str(e):
            raise HTTPException(status_code=412, detail="Precondition Failed - Resource has been modified")
        raise HTTPException(status_code=400, detail=str(e))

@router.patch("/course-section-assets/{assets_id}", response_model=Dict[str, Any])
async def partial_update_course_section_assets(
    assets_id: str,
    assets_data: Dict[str, Any],
    response: Response,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    try:
        if if_match:
            # Atomic update with ETag verification
            updated_assets = service.atomic_update_assets(assets_id, assets_data, if_match)
            if not updated_assets:
                raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
        else:
            # Regular update without ETag verification
            updated_assets, _ = service.update_assets(assets_id, assets_data)
        
        if not updated_assets:
            raise HTTPException(status_code=404, detail="Course section assets not found")
        
        # Generate new ETag for updated resource
        _, new_etag = service.get_assets_with_etag(assets_id)
        if new_etag:
            response.headers["ETag"] = new_etag
        
        return updated_assets
        
    except ValueError as e:
        if "ETag mismatch" in str(e):
            raise HTTPException(status_code=412, detail="Precondition Failed - Resource has been modified")
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/course-section-assets/{assets_id}")
async def delete_course_section_assets(
    assets_id: str,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    deleted, etag_match = service.delete_assets(assets_id, if_match)
    
    if not etag_match:
        raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Course section assets not found")
    
    return {"message": "Course section assets deleted successfully"}
```

### routers/courses.py

```
from fastapi import APIRouter, HTTPException, Depends, Query, Header, Response
from typing import List, Dict, Any, Optional

from db.conn import get_database
from services.course_service import CourseService
from auth.config import get_optional_user
from utils.etag import generate_etag, verify_if_none_match

router = APIRouter()

def get_course_service():
    db = get_database()
    collection = db["course"]
    return CourseService(collection)

@router.get("/courses", response_model=List[Dict[str, Any]])
async def get_courses(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_optional_user)
):
    courses = service.get_all_courses(skip=skip, limit=limit)
    return courses

@router.get("/courses/{course_id}", response_model=Dict[str, Any])
async def get_course(
    course_id: str,
    response: Response,
    if_none_match: Optional[str] = Header(None, alias="If-None-Match"),
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_optional_user)
):
    course, etag = service.get_course_with_etag(course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    # Check If-None-Match for conditional GET
    if if_none_match and verify_if_none_match(course, if_none_match):
        response.status_code = 304  # Not Modified
        return Response(content=None, status_code=304)
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return course

@router.head("/courses/{course_id}")
async def head_course(
    course_id: str,
    response: Response,
    if_none_match: Optional[str] = Header(None, alias="If-None-Match"),
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_optional_user)
):
    """HEAD request to get course metadata including ETag"""
    course, etag = service.get_course_with_etag(course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    # Check If-None-Match for conditional HEAD
    if if_none_match and verify_if_none_match(course, if_none_match):
        response.status_code = 304  # Not Modified
        return Response(content=None, status_code=304)
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return Response(headers=dict(response.headers))

# ... rest of the courses router remains the same

@router.post("/courses", response_model=Dict[str, Any])
async def create_course(
    course_data: Dict[str, Any],
    response: Response,
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_optional_user)
):
    try:
        course = service.create_course(course_data)
        
        # Generate and add ETag for the newly created resource
        course_with_etag, etag = service.get_course_with_etag(str(course["_id"]))
        if etag:
            response.headers["ETag"] = etag
            response.headers["Location"] = f"/api/v1/courses/{course['_id']}"
            response.status_code = 201  # Created
        
        return course
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/courses/{course_id}", response_model=Dict[str, Any])
async def update_course(
    course_id: str,
    course_data: Dict[str, Any],
    response: Response,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_optional_user)
):
    try:
        if if_match:
            # Atomic update with ETag verification
            updated_course = service.atomic_update_course(course_id, course_data, if_match)
            if not updated_course:
                raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
        else:
            # Regular update without ETag verification
            updated_course, _ = service.update_course(course_id, course_data)
        
        if not updated_course:
            raise HTTPException(status_code=404, detail="Course not found")
        
        # Generate new ETag for updated resource
        _, new_etag = service.get_course_with_etag(course_id)
        if new_etag:
            response.headers["ETag"] = new_etag
        
        return updated_course
        
    except ValueError as e:
        if "ETag mismatch" in str(e):
            raise HTTPException(status_code=412, detail="Precondition Failed - Resource has been modified")
        raise HTTPException(status_code=400, detail=str(e))

@router.patch("/courses/{course_id}", response_model=Dict[str, Any])
async def partial_update_course(
    course_id: str,
    course_data: Dict[str, Any],
    response: Response,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_optional_user)
):
    try:
        if if_match:
            # Atomic update with ETag verification
            updated_course = service.atomic_update_course(course_id, course_data, if_match)
            if not updated_course:
                raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
        else:
            # Regular update without ETag verification
            updated_course, _ = service.update_course(course_id, course_data)
        
        if not updated_course:
            raise HTTPException(status_code=404, detail="Course not found")
        
        # Generate new ETag for updated resource
        _, new_etag = service.get_course_with_etag(course_id)
        if new_etag:
            response.headers["ETag"] = new_etag
        
        return updated_course
        
    except ValueError as e:
        if "ETag mismatch" in str(e):
            raise HTTPException(status_code=412, detail="Precondition Failed - Resource has been modified")
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/courses/{course_id}")
async def delete_course(
    course_id: str,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_optional_user)
):
    deleted, etag_match = service.delete_course(course_id, if_match)
    
    if not etag_match:
        raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Course not found")
    
    return {"message": "Course deleted successfully"}

@router.get("/courses/search/{query}", response_model=List[Dict[str, Any]])
async def search_courses(
    query: str,
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_optional_user)
):
    return service.search_courses(query)
```

### routers/health.py

```
from fastapi import APIRouter
from services.health_service import HealthService

router = APIRouter()

@router.get("/health")
async def health_check():
    """Comprehensive health check with system information"""
    return await HealthService.get_comprehensive_health()

@router.get("/health/basic")
async def health_check_basic():
    """Basic health check without detailed system info"""
    return await HealthService.get_basic_health()

@router.get("/health/system")
async def health_check_system():
    """Detailed system information only"""
    return await HealthService.get_system_info()

@router.get("/health/database")
async def health_check_database():
    """Database health check only"""
    return await HealthService.get_database_health()
```

### routers/section_bookmarks.py

```
from fastapi import APIRouter, HTTPException, Depends, Query, Header, Response
from typing import List, Dict, Any, Optional

from db.conn import get_database
from services.section_bookmark_service import SectionBookmarkService
from auth.dependencies import get_current_active_user

router = APIRouter()

def get_section_bookmark_service():
    db = get_database()
    collection = db["sectionBookmarks"]
    return SectionBookmarkService(collection)

@router.get("/bookmarks", response_model=List[Dict[str, Any]])
async def get_user_bookmarks(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    course_id: Optional[str] = Query(None, description="Filter by course ID"),
    user_id: Optional[str] = Query(None, description="Filter by User ID"),
    include_inactive: bool = Query(True, description="Include inactive bookmarks"),
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    
    """Get all bookmarks for the current user"""
    #print(user_id) 
    #user_id = current_user["_id"]
    is_active_filter = None if include_inactive else True

    return service.get_user_bookmarks(
        user_id=user_id,
        skip=skip,
        limit=limit,
        course_id=course_id,
        is_active = is_active_filter
    )

@router.get("/bookmarks/{bookmark_id}", response_model=Dict[str, Any])
async def get_bookmark(
    bookmark_id: str,
    response: Response,
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Get specific bookmark by ID"""
    user_id = current_user["_id"]
    bookmark, etag = service.get_bookmark_with_etag(bookmark_id, user_id)
    
    if not bookmark:
        raise HTTPException(status_code=404, detail="Bookmark not found")
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return bookmark

@router.head("/bookmarks/{bookmark_id}")
async def head_bookmark(
    bookmark_id: str,
    response: Response,
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """HEAD request to get bookmark metadata including ETag"""
    user_id = current_user["_id"]
    bookmark, etag = service.get_bookmark_with_etag(bookmark_id, user_id)
    
    if not bookmark:
        raise HTTPException(status_code=404, detail="Bookmark not found")
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return Response(headers=dict(response.headers))

@router.post("/bookmarks", response_model=Dict[str, Any])
async def create_bookmark(
    bookmark_data: Dict[str, Any],
    response: Response,
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new bookmark"""
    print("Create " + current_user["_id"])
    try:
        user_id = current_user["_id"]
        
        # Ensure the bookmark is created for the current user
        # No Check required
        #if bookmark_data.get("userId") != user_id:
        #    raise HTTPException(status_code=403, detail="Cannot create bookmark for another user")
        
        bookmark = service.create_bookmark(bookmark_data, user_id)
        
        # Generate and add ETag for the newly created resource
        bookmark_with_etag, etag = service.get_bookmark_with_etag(bookmark["_id"], user_id)
        if etag:
            response.headers["ETag"] = etag
            response.headers["Location"] = f"/api/v1/bookmarks/{bookmark['_id']}"
            response.status_code = 201  # Created
        
        return bookmark
    except ValueError as e:
        if "already exists" in str(e):
            raise HTTPException(status_code=409, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/bookmarks/{bookmark_id}", response_model=Dict[str, Any])
async def update_bookmark(
    bookmark_id: str,
    bookmark_data: Dict[str, Any],
    response: Response,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Update a bookmark"""
    print 
    try:
        #user_id = current_user["_id"]
        user_id = bookmark_data["userId"]
        print(user_id) 
        if if_match:
            # Atomic update with ETag verification
            updated_bookmark = service.atomic_update_bookmark(bookmark_id, bookmark_data, user_id, if_match)
            if not updated_bookmark:
                raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
            print("if_match")
        else:
            # Regular update without ETag verification
            updated_bookmark, _ = service.update_bookmark(bookmark_id, bookmark_data, user_id)
            print("if_match NO")
        
        if not updated_bookmark:
            raise HTTPException(status_code=404, detail="Bookmark not found")
        
        # Generate new ETag for updated resource
        _, new_etag = service.get_bookmark_with_etag(bookmark_id, user_id)
        if new_etag:
            response.headers["ETag"] = new_etag
        
        return updated_bookmark
        
    except ValueError as e:
        if "ETag mismatch" in str(e):
            raise HTTPException(status_code=412, detail="Precondition Failed - Resource has been modified")
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/bookmarks/{bookmark_id}")
async def delete_bookmark(
    bookmark_id: str,
    permanent: bool = Query(True, description="Permanently delete instead of soft delete"),
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Delete a bookmark (soft delete by default)"""
    user_id = current_user["_id"]
    
    if permanent:
        deleted, etag_match = service.hard_delete_bookmark(bookmark_id, user_id, if_match)
    else:
        deleted, etag_match = service.delete_bookmark(bookmark_id, user_id, if_match)
    
    if not etag_match:
        raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Bookmark not found")
    
    action = "permanently deleted" if permanent else "deleted"
    return {"message": f"Bookmark {action} successfully"}

@router.get("/bookmarks/search", response_model=List[Dict[str, Any]])
async def search_bookmarks(
    query: str = Query(..., description="Search in title and notes"),
    tags: str = Query(None, description="Comma-separated tags to filter by"),
    course_id: Optional[str] = Query(None, description="Filter by course ID"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Search bookmarks by title, notes, or tags"""
    try:
        user_id = current_user["_id"]
        
        tag_list = [tag.strip() for tag in tags.split(",")] if tags else None
        
        results = service.search_bookmarks(
            user_id=user_id,
            query=query,
            tags=tag_list,
            course_id=course_id,
            skip=skip,
            limit=limit
        )
        
        return results
        
    except Exception as e:
        logger.error(f"Error searching bookmarks: {e}")
        raise HTTPException(status_code=500, detail="Search failed")

@router.get("/sections/{section_id}/bookmarks", response_model=List[Dict[str, Any]])
async def get_section_bookmarks(
    section_id: str,
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Get all bookmarks for a specific section"""
    user_id = current_user["_id"]
    bookmarks = service.get_bookmarks_by_section(user_id, section_id)
    return bookmarks

@router.get("/bookmarks/stats", response_model=Dict[str, Any])
async def get_bookmark_stats(
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Get bookmark statistics for the current user"""
    user_id = current_user["_id"]
    stats = service.get_bookmark_stats(user_id)
    return stats

@router.patch("/bookmarks/{bookmark_id}/restore")
async def restore_bookmark(
    bookmark_id: str,
    service: SectionBookmarkService = Depends(get_section_bookmark_service),
    current_user: dict = Depends(get_current_active_user)
):
    """Restore a soft-deleted bookmark"""
    user_id = current_user["_id"]
    
    updated_bookmark, _ = service.update_bookmark(
        bookmark_id, 
        {"isActive": True}, 
        user_id
    )
    
    if not updated_bookmark:
        raise HTTPException(status_code=404, detail="Bookmark not found")
    
    return {"message": "Bookmark restored successfully", "bookmark": updated_bookmark}
```

### services/continue_watching_service.py

```
from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime, timedelta

from models.continue_watching import ContinueWatchingModel
from utils.validation import validate_object_id
from utils.etag import generate_etag, verify_etag

logger = logging.getLogger(__name__)

class ContinueWatchingService:
    def __init__(self, collection):
        self.collection = collection

    def get_user_continue_watching(self, user_id: str, limit: int = 20, 
                                  include_completed: bool = False) -> List[Dict[str, Any]]:
        """Get continue watching items for a user, sorted by last watched"""
        try:
            if not validate_object_id(user_id):
                return []
            
            query = {"userId": ObjectId(user_id), "isActive": True}
            
            if not include_completed:
                query["completed"] = False
            
            # Only include items watched in the last 30 days
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)
            query["lastWatchedAt"] = {"$gte": thirty_days_ago}
            
            cursor = self.collection.find(query).sort("lastWatchedAt", -1).limit(limit)
            progress_items = list(cursor)
            
            logger.info(f"Retrieved {len(progress_items)} continue watching items for user {user_id}")
            return ContinueWatchingModel.serialize_watch_progress_list(progress_items)
        except Exception as e:
            logger.error(f"Error retrieving continue watching for user {user_id}: {e}")
            raise

    def get_watch_progress_by_content(self, user_id: str, content_id: str) -> Optional[Dict[str, Any]]:
        """Get watch progress for specific content"""
        try:
            if not validate_object_id(user_id) or not validate_object_id(content_id):
                return None
            
            progress = self.collection.find_one({
                "userId": ObjectId(user_id),
                "contentId": ObjectId(content_id),
                "isActive": True
            })
            
            return ContinueWatchingModel.serialize_watch_progress(progress)
        except Exception as e:
            logger.error(f"Error retrieving watch progress for content {content_id}: {e}")
            raise

    def get_watch_progress_with_etag(self, progress_id: str, user_id: str) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        """Get watch progress with its ETag"""
        try:
            if not validate_object_id(progress_id) or not validate_object_id(user_id):
                return None, None
            
            progress = self.collection.find_one({
                "_id": ObjectId(progress_id),
                "userId": ObjectId(user_id)
            })
            
            if not progress:
                return None, None
            
            serialized_progress = ContinueWatchingModel.serialize_watch_progress(progress)
            etag = generate_etag(progress)
            
            return serialized_progress, etag
        except Exception as e:
            logger.error(f"Error retrieving watch progress with ETag {progress_id}: {e}")
            raise

    def upsert_watch_progress(self, progress_data: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        """Create or update watch progress"""
        try:
            # Validate required fields
            required_fields = ["userId", "courseId", "sectionId", "contentId"]
            for field in required_fields:
                if field not in progress_data:
                    raise ValueError(f"Missing required field: {field}")
                if not validate_object_id(progress_data[field]):
                    raise ValueError(f"Invalid {field} format")
            
            # Check if progress already exists for this user and content
            existing_progress = self.collection.find_one({
                "userId": ObjectId(progress_data["userId"]),
                "contentId": ObjectId(progress_data["contentId"]),
                "isActive": True
            })
            
            if existing_progress:
                # Update existing progress
                update_doc = ContinueWatchingModel.update_watch_progress(progress_data, user_id)
                
                result = self.collection.update_one(
                    {"_id": existing_progress["_id"]},
                    {"$set": update_doc}
                )
                
                if result.modified_count > 0:
                    updated_progress = self.collection.find_one({"_id": existing_progress["_id"]})
                    logger.info(f"Updated watch progress for content {progress_data['contentId']}")
                    return ContinueWatchingModel.serialize_watch_progress(updated_progress)
                else:
                    return ContinueWatchingModel.serialize_watch_progress(existing_progress)
            else:
                # Create new progress document
                progress_doc = ContinueWatchingModel.create_watch_progress(progress_data, user_id)
                
                result = self.collection.insert_one(progress_doc)
                created_progress = self.collection.find_one({"_id": result.inserted_id})
                logger.info(f"Created watch progress for content {progress_data['contentId']}")
                
                return ContinueWatchingModel.serialize_watch_progress(created_progress)
                
        except Exception as e:
            logger.error(f"Error upserting watch progress: {e}")
            raise

    def update_watch_progress(self, progress_id: str, progress_data: Dict[str, Any], 
                            user_id: str, if_match: str = None) -> tuple[Optional[Dict[str, Any]], bool]:
        """Update watch progress with ETag verification"""
        try:
            if not validate_object_id(progress_id) or not validate_object_id(user_id):
                return None, False
            
            # Get current progress data for ETag verification
            current_progress = self.collection.find_one({
                "_id": ObjectId(progress_id),
                "userId": ObjectId(user_id)
            })
            
            if not current_progress:
                return None, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_progress, if_match):
                logger.warning(f"ETag mismatch for watch progress {progress_id}")
                return None, False
            
            # Create update document
            update_doc = ContinueWatchingModel.update_watch_progress(progress_data, user_id)
            
            if not update_doc:
                return None, True  # No changes, but ETag matches
            
            # Update in database
            result = self.collection.update_one(
                {
                    "_id": ObjectId(progress_id),
                    "userId": ObjectId(user_id)
                },
                {"$set": update_doc}
            )
            
            if result.modified_count == 0:
                return None, True  # No changes made, but ETag matches
            
            # Retrieve updated progress
            updated_progress = self.collection.find_one({"_id": ObjectId(progress_id)})
            logger.info(f"Updated watch progress with ID: {progress_id}")
            
            return ContinueWatchingModel.serialize_watch_progress(updated_progress), True
        except Exception as e:
            logger.error(f"Error updating watch progress {progress_id}: {e}")
            raise

    def mark_as_completed(self, content_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Mark content as completed"""
        try:
            if not validate_object_id(user_id) or not validate_object_id(content_id):
                return None
            
            update_data = {
                "completed": True,
                "progressPercentage": 100,
                "currentTime": 0  # Reset for potential re-watching
            }
            
            result = self.collection.update_one(
                {
                    "userId": ObjectId(user_id),
                    "contentId": ObjectId(content_id),
                    "isActive": True
                },
                {
                    "$set": {
                        **update_data,
                        "updatedAt": datetime.utcnow(),
                        "updatedBy": ObjectId(user_id),
                        "lastWatchedAt": datetime.utcnow()
                    }
                }
            )
            
            if result.modified_count > 0:
                updated_progress = self.collection.find_one({
                    "userId": ObjectId(user_id),
                    "contentId": ObjectId(content_id)
                })
                logger.info(f"Marked content {content_id} as completed for user {user_id}")
                return ContinueWatchingModel.serialize_watch_progress(updated_progress)
            
            return None
        except Exception as e:
            logger.error(f"Error marking content as completed: {e}")
            raise

    def reset_progress(self, content_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Reset watch progress for content"""
        try:
            if not validate_object_id(user_id) or not validate_object_id(content_id):
                return None
            
            update_data = {
                "currentTime": 0,
                "progressPercentage": 0,
                "completed": False
            }
            
            result = self.collection.update_one(
                {
                    "userId": ObjectId(user_id),
                    "contentId": ObjectId(content_id),
                    "isActive": True
                },
                {
                    "$set": {
                        **update_data,
                        "updatedAt": datetime.utcnow(),
                        "updatedBy": ObjectId(user_id),
                        "lastWatchedAt": datetime.utcnow()
                    }
                }
            )
            
            if result.modified_count > 0:
                updated_progress = self.collection.find_one({
                    "userId": ObjectId(user_id),
                    "contentId": ObjectId(content_id)
                })
                logger.info(f"Reset progress for content {content_id} for user {user_id}")
                return ContinueWatchingModel.serialize_watch_progress(updated_progress)
            
            return None
        except Exception as e:
            logger.error(f"Error resetting progress: {e}")
            raise

    def get_recently_completed(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recently completed content"""
        try:
            if not validate_object_id(user_id):
                return []
            
            cursor = self.collection.find({
                "userId": ObjectId(user_id),
                "completed": True,
                "isActive": True
            }).sort("lastWatchedAt", -1).limit(limit)
            
            completed_items = list(cursor)
            return ContinueWatchingModel.serialize_watch_progress_list(completed_items)
        except Exception as e:
            logger.error(f"Error retrieving recently completed for user {user_id}: {e}")
            raise

    def get_watch_statistics(self, user_id: str) -> Dict[str, Any]:
        """Get watch statistics for a user"""
        try:
            if not validate_object_id(user_id):
                return {}
            
            # Total watch time (in seconds)
            total_watch_time_result = list(self.collection.aggregate([
                {"$match": {"userId": ObjectId(user_id), "isActive": True}},
                {"$group": {"_id": None, "totalWatchTime": {"$sum": "$currentTime"}}}
            ]))
            
            total_watch_time = total_watch_time_result[0]["totalWatchTime"] if total_watch_time_result else 0
            
            # Content statistics
            total_content = self.collection.count_documents({
                "userId": ObjectId(user_id),
                "isActive": True
            })
            
            completed_content = self.collection.count_documents({
                "userId": ObjectId(user_id),
                "completed": True,
                "isActive": True
            })
            
            # Recent activity (last 7 days)
            week_ago = datetime.utcnow() - timedelta(days=7)
            recent_activity = self.collection.count_documents({
                "userId": ObjectId(user_id),
                "isActive": True,
                "lastWatchedAt": {"$gte": week_ago}
            })
            
            # Most watched courses
            course_stats = list(self.collection.aggregate([
                {"$match": {"userId": ObjectId(user_id), "isActive": True}},
                {"$group": {"_id": "$courseId", "watchCount": {"$sum": 1}, "totalTime": {"$sum": "$currentTime"}}},
                {"$sort": {"watchCount": -1}},
                {"$limit": 5}
            ]))
            
            return {
                "totalWatchTime": total_watch_time,
                "totalContent": total_content,
                "completedContent": completed_content,
                "completionRate": (completed_content / total_content * 100) if total_content > 0 else 0,
                "recentActivity7Days": recent_activity,
                "topCourses": [
                    {
                        "courseId": str(stat["_id"]),
                        "watchCount": stat["watchCount"],
                        "totalTime": stat["totalTime"]
                    } for stat in course_stats
                ]
            }
        except Exception as e:
            logger.error(f"Error getting watch statistics for user {user_id}: {e}")
            raise

    def cleanup_old_progress(self, user_id: str, days_old: int = 90) -> int:
        """Clean up watch progress older than specified days (soft delete)"""
        try:
            if not validate_object_id(user_id):
                return 0
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_old)
            
            result = self.collection.update_many(
                {
                    "userId": ObjectId(user_id),
                    "lastWatchedAt": {"$lt": cutoff_date},
                    "isActive": True
                },
                {
                    "$set": {
                        "isActive": False,
                        "updatedAt": datetime.utcnow(),
                        "updatedBy": ObjectId(user_id)
                    }
                }
            )
            
            cleaned_count = result.modified_count
            if cleaned_count > 0:
                logger.info(f"Cleaned up {cleaned_count} old watch progress records for user {user_id}")
            
            return cleaned_count
        except Exception as e:
            logger.error(f"Error cleaning up old progress for user {user_id}: {e}")
            raise

    # Device-related methods
    def get_watch_progress_by_device(self, user_id: str, device_type: str = None, 
                                   platform: str = None, limit: int = 20) -> List[Dict[str, Any]]:
        """Get watch progress filtered by device information"""
        try:
            if not validate_object_id(user_id):
                return []
            
            query = {"userId": ObjectId(user_id), "isActive": True}
            
            # Add device filters if provided
            device_filters = {}
            if device_type:
                device_filters["deviceInfo.deviceType"] = device_type
            if platform:
                device_filters["deviceInfo.platform"] = platform
            
            if device_filters:
                query.update(device_filters)
            
            cursor = self.collection.find(query).sort("lastWatchedAt", -1).limit(limit)
            progress_items = list(cursor)
            
            logger.info(f"Retrieved {len(progress_items)} progress items for user {user_id} with device filters")
            return ContinueWatchingModel.serialize_watch_progress_list(progress_items)
        except Exception as e:
            logger.error(f"Error retrieving progress by device: {e}")
            raise

    def get_device_statistics(self, user_id: str) -> Dict[str, Any]:
        """Get device usage statistics for a user"""
        try:
            if not validate_object_id(user_id):
                return {}
            
            # Device type distribution
            device_stats = list(self.collection.aggregate([
                {"$match": {"userId": ObjectId(user_id), "isActive": True}},
                {"$group": {
                    "_id": "$deviceInfo.deviceType",
                    "count": {"$sum": 1},
                    "totalWatchTime": {"$sum": "$currentTime"},
                    "lastWatched": {"$max": "$lastWatchedAt"}
                }},
                {"$sort": {"count": -1}}
            ]))
            
            # Platform distribution
            platform_stats = list(self.collection.aggregate([
                {"$match": {"userId": ObjectId(user_id), "isActive": True}},
                {"$group": {
                    "_id": "$deviceInfo.platform",
                    "count": {"$sum": 1}
                }},
                {"$sort": {"count": -1}}
            ]))
            
            # Browser distribution
            browser_stats = list(self.collection.aggregate([
                {"$match": {"userId": ObjectId(user_id), "isActive": True}},
                {"$group": {
                    "_id": "$deviceInfo.browser",
                    "count": {"$sum": 1}
                }},
                {"$sort": {"count": -1}}
            ]))
            
            # Most recent devices
            recent_devices = list(self.collection.find(
                {"userId": ObjectId(user_id), "isActive": True}
            ).sort("lastWatchedAt", -1).limit(5))
            
            return {
                "deviceTypes": [
                    {
                        "deviceType": stat["_id"] or "Unknown",
                        "count": stat["count"],
                        "totalWatchTime": stat["totalWatchTime"],
                        "lastWatched": stat["lastWatched"].isoformat() if stat["lastWatched"] else None
                    } for stat in device_stats
                ],
                "platforms": [
                    {
                        "platform": stat["_id"] or "Unknown", 
                        "count": stat["count"]
                    } for stat in platform_stats
                ],
                "browsers": [
                    {
                        "browser": stat["_id"] or "Unknown",
                        "count": stat["count"]
                    } for stat in browser_stats
                ],
                "recentDevices": ContinueWatchingModel.serialize_watch_progress_list(recent_devices)
            }
        except Exception as e:
            logger.error(f"Error getting device statistics for user {user_id}: {e}")
            raise

    def get_popular_devices_across_platform(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most popular devices across all users (admin only)"""
        try:
            device_stats = list(self.collection.aggregate([
                {"$match": {"isActive": True}},
                {"$group": {
                    "_id": {
                        "deviceType": "$deviceInfo.deviceType",
                        "platform": "$deviceInfo.platform",
                        "browser": "$deviceInfo.browser"
                    },
                    "userCount": {"$addToSet": "$userId"},
                    "totalSessions": {"$sum": 1},
                    "totalWatchTime": {"$sum": "$currentTime"}
                }},
                {"$project": {
                    "deviceType": "$_id.deviceType",
                    "platform": "$_id.platform", 
                    "browser": "$_id.browser",
                    "userCount": {"$size": "$userCount"},
                    "totalSessions": 1,
                    "totalWatchTime": 1
                }},
                {"$sort": {"userCount": -1, "totalSessions": -1}},
                {"$limit": limit}
            ]))
            
            return device_stats
        except Exception as e:
            logger.error(f"Error getting popular devices: {e}")
            raise

    def migrate_progress_to_new_device(self, user_id: str, old_device_info: Dict[str, Any], 
                                     new_device_info: Dict[str, Any]) -> Dict[str, Any]:
        """Migrate progress from one device to another"""
        try:
            if not validate_object_id(user_id):
                return {"migrated": 0, "errors": []}
            
            # Find progress items from old device
            old_device_query = {"userId": ObjectId(user_id), "isActive": True}
            if old_device_info.get("deviceType"):
                old_device_query["deviceInfo.deviceType"] = old_device_info["deviceType"]
            if old_device_info.get("platform"):
                old_device_query["deviceInfo.platform"] = old_device_info["platform"]
            
            progress_items = list(self.collection.find(old_device_query))
            
            migrated_count = 0
            errors = []
            
            for item in progress_items:
                try:
                    # Update device info while keeping progress data
                    result = self.collection.update_one(
                        {"_id": item["_id"]},
                        {"$set": {
                            "deviceInfo": new_device_info,
                            "updatedAt": datetime.utcnow(),
                            "updatedBy": ObjectId(user_id)
                        }}
                    )
                    
                    if result.modified_count > 0:
                        migrated_count += 1
                        
                except Exception as e:
                    errors.append(f"Failed to migrate item {item['_id']}: {str(e)}")
            
            logger.info(f"Migrated {migrated_count} progress items for user {user_id}")
            return {
                "migrated": migrated_count,
                "total": len(progress_items),
                "errors": errors
            }
        except Exception as e:
            logger.error(f"Error migrating progress to new device: {e}")
            raise

    # Admin methods
    def get_all_continue_watching(self, limit: int = 100, skip: int = 0) -> List[Dict[str, Any]]:
        """Get all continue watching items (admin only)"""
        try:
            cursor = self.collection.find({"isActive": True}) \
                .sort("lastWatchedAt", -1) \
                .skip(skip) \
                .limit(limit)
            
            progress_items = list(cursor)
            logger.info(f"Retrieved {len(progress_items)} continue watching items for admin")
            return ContinueWatchingModel.serialize_watch_progress_list(progress_items)
        except Exception as e:
            logger.error(f"Error retrieving all continue watching: {e}")
            raise

    def get_continue_watching_by_course(self, course_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get continue watching items for a specific course (admin only)"""
        try:
            if not validate_object_id(course_id):
                return []
            
            cursor = self.collection.find({
                "courseId": ObjectId(course_id),
                "isActive": True
            }).sort("lastWatchedAt", -1).limit(limit)
            
            progress_items = list(cursor)
            return ContinueWatchingModel.serialize_watch_progress_list(progress_items)
        except Exception as e:
            logger.error(f"Error retrieving continue watching for course {course_id}: {e}")
            raise

    def get_recent_activity(self, hours: int = 24, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent watch activity across all users (admin only)"""
        try:
            time_threshold = datetime.utcnow() - timedelta(hours=hours)
            
            cursor = self.collection.find({
                "lastWatchedAt": {"$gte": time_threshold},
                "isActive": True
            }).sort("lastWatchedAt", -1).limit(limit)
            
            activity_items = list(cursor)
            return ContinueWatchingModel.serialize_watch_progress_list(activity_items)
        except Exception as e:
            logger.error(f"Error retrieving recent activity: {e}")
            raise

    def bulk_update_progress(self, updates: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Bulk update watch progress (admin only)"""
        try:
            results = {
                "processed": 0,
                "updated": 0,
                "errors": []
            }
            
            for update_data in updates:
                try:
                    if not all(key in update_data for key in ["userId", "contentId"]):
                        results["errors"].append(f"Missing required fields in update: {update_data}")
                        continue
                    
                    user_id = update_data["userId"]
                    content_id = update_data["contentId"]
                    
                    if not validate_object_id(user_id) or not validate_object_id(content_id):
                        results["errors"].append(f"Invalid ID format in: {update_data}")
                        continue
                    
                    # Use upsert to create or update
                    progress_data = {
                        "userId": user_id,
                        "contentId": content_id,
                        "courseId": update_data.get("courseId", ""),
                        "sectionId": update_data.get("sectionId", ""),
                        "currentTime": update_data.get("currentTime", 0),
                        "duration": update_data.get("duration", 0),
                        "progressPercentage": update_data.get("progressPercentage", 0),
                        "completed": update_data.get("completed", False)
                    }
                    
                    self.upsert_watch_progress(progress_data, user_id)
                    results["updated"] += 1
                    
                except Exception as e:
                    results["errors"].append(f"Error processing {update_data}: {str(e)}")
                
                results["processed"] += 1
            
            logger.info(f"Bulk update processed: {results}")
            return results
        except Exception as e:
            logger.error(f"Error in bulk update: {e}")
            raise
```

### services/course_content_service.py

```
from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging
import re

from models.course_content import CourseContentModel
from utils.validation import validate_course_content_data, validate_object_id
from utils.etag import generate_etag, verify_etag

logger = logging.getLogger(__name__)

class CourseContentService:
    def __init__(self, collection):
        self.collection = collection

    def get_all_contents(self, skip: int = 0, limit: int = 100, fields: List[str] = None) -> List[Dict[str, Any]]:
        try:
            # Build projection for field selection
            projection = self._build_projection(fields)
            
            cursor = self.collection.find({}, projection).skip(skip).limit(limit)
            contents = list(cursor)
            logger.info(f"Retrieved {len(contents)} course contents")
            return CourseContentModel.serialize_content_list(contents)
        except Exception as e:
            logger.error(f"Error retrieving course contents: {e}")
            raise

    def get_content_by_id(self, content_id: str, fields: List[str] = None) -> Optional[Dict[str, Any]]:
        try:
            if not validate_object_id(content_id):
                return None
            
            projection = self._build_projection(fields)
            content = self.collection.find_one({"_id": ObjectId(content_id)}, projection)
            return CourseContentModel.serialize_content(content)
        except Exception as e:
            logger.error(f"Error retrieving course content {content_id}: {e}")
            raise

    def get_content_with_etag(self, content_id: str, fields: List[str] = None) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        Get course content with its ETag
        Returns (content_data, etag) tuple
        """
        try:
            if not validate_object_id(content_id):
                return None, None
            
            # For ETag generation, we need the full document
            content = self.collection.find_one({"_id": ObjectId(content_id)})
            if not content:
                return None, None
            
            # Apply field projection for the returned data
            serialized_content = CourseContentModel.serialize_content(content)
            if fields:
                serialized_content = self._filter_fields(serialized_content, fields)
            
            etag = generate_etag(content)
            
            return serialized_content, etag
        except Exception as e:
            logger.error(f"Error retrieving course content with ETag {content_id}: {e}")
            raise

    def get_contents_by_course(self, course_id: str, fields: List[str] = None) -> List[Dict[str, Any]]:
        try:
            if not validate_object_id(course_id):
                return []
            
            projection = self._build_projection(fields)
            cursor = self.collection.find({"courseId": ObjectId(course_id)}, projection)
            contents = list(cursor)
            logger.info(f"Retrieved {len(contents)} contents for course {course_id}")
            return CourseContentModel.serialize_content_list(contents)
        except Exception as e:
            logger.error(f"Error retrieving contents for course {course_id}: {e}")
            raise

    def search_in_transcript(self, keywords: List[str], course_id: Optional[str] = None, 
                           skip: int = 0, limit: int = 100, fields: List[str] = None) -> List[Dict[str, Any]]:
        """
        Search for multiple keywords in lessonTranscript field
        Supports partial matches and case-insensitive search
        """
        try:
            if not keywords:
                return []
            
            # Build search query for multiple keywords
            search_conditions = []
            
            for keyword in keywords:
                if keyword.strip():  # Skip empty keywords
                    # Create regex pattern for case-insensitive partial match
                    regex_pattern = f".*{re.escape(keyword.strip())}.*"
                    search_conditions.append({
                        "lessonTranscript": {
                            "$regex": regex_pattern,
                            "$options": "i"  # Case insensitive
                        }
                    })
            
            if not search_conditions:
                return []
            
            # Combine conditions with AND logic (all keywords must match)
            query = {"$and": search_conditions}
            
            # Filter by course if course_id is provided
            if course_id and validate_object_id(course_id):
                query["courseId"] = ObjectId(course_id)
            
            # Build projection for field selection
            projection = self._build_projection(fields)
            
            # Execute search
            cursor = self.collection.find(query, projection).skip(skip).limit(limit)
            contents = list(cursor)
            
            logger.info(f"Found {len(contents)} contents matching keywords: {keywords}")
            return CourseContentModel.serialize_content_list(contents)
            
        except Exception as e:
            logger.error(f"Error searching in transcript: {e}")
            raise

    def search_in_multiple_fields(self, query: str, fields: List[str] = None, 
                                search_fields: List[str] = None, course_id: Optional[str] = None,
                                skip: int = 0, limit: int = 100, return_fields: List[str] = None) -> List[Dict[str, Any]]:
        """
        Search for query string in multiple fields
        """
        try:
            if not query or not query.strip():
                return []
            
            search_query = query.strip()
            
            # Default fields to search in
            if search_fields is None:
                search_fields = ["title", "section", "lessonDescription", "lessonTranscript"]
            
            # Build search conditions for each field
            search_conditions = []
            
            for field in search_fields:
                search_conditions.append({
                    field: {
                        "$regex": f".*{re.escape(search_query)}.*",
                        "$options": "i"
                    }
                })
            
            # Combine conditions with OR logic
            query = {"$or": search_conditions}
            
            # Filter by course if course_id is provided
            if course_id and validate_object_id(course_id):
                query["courseId"] = ObjectId(course_id)
            
            # Build projection for field selection
            projection = self._build_projection(return_fields)
            
            # Execute search
            cursor = self.collection.find(query, projection).skip(skip).limit(limit)
            contents = list(cursor)
            
            logger.info(f"Found {len(contents)} contents matching '{search_query}' in fields: {search_fields}")
            return CourseContentModel.serialize_content_list(contents)
            
        except Exception as e:
            logger.error(f"Error searching in multiple fields: {e}")
            raise

    def advanced_search(self, search_criteria: Dict[str, Any], 
                       skip: int = 0, limit: int = 100, fields: List[str] = None) -> List[Dict[str, Any]]:
        """
        Advanced search with multiple criteria
        """
        try:
            query = {}
            
            # Text search in transcript
            if search_criteria.get("transcript_keywords"):
                keywords = search_criteria["transcript_keywords"]
                if isinstance(keywords, str):
                    keywords = [keywords]
                
                transcript_conditions = []
                for keyword in keywords:
                    if keyword.strip():
                        transcript_conditions.append({
                            "lessonTranscript": {
                                "$regex": f".*{re.escape(keyword.strip())}.*",
                                "$options": "i"
                            }
                        })
                
                if transcript_conditions:
                    if len(transcript_conditions) == 1:
                        query.update(transcript_conditions[0])
                    else:
                        query["$and"] = transcript_conditions
            
            # Course filter
            if search_criteria.get("course_id") and validate_object_id(search_criteria["course_id"]):
                query["courseId"] = ObjectId(search_criteria["course_id"])
            
            # Section filter
            if search_criteria.get("section"):
                query["section"] = {
                    "$regex": f".*{re.escape(search_criteria['section'])}.*",
                    "$options": "i"
                }
            
            # Title filter
            if search_criteria.get("title"):
                query["title"] = {
                    "$regex": f".*{re.escape(search_criteria['title'])}.*",
                    "$options": "i"
                }
            
            # File size range
            if search_criteria.get("min_file_size") or search_criteria.get("max_file_size"):
                file_size_query = {}
                if search_criteria.get("min_file_size"):
                    file_size_query["$gte"] = search_criteria["min_file_size"]
                if search_criteria.get("max_file_size"):
                    file_size_query["$lte"] = search_criteria["max_file_size"]
                query["fileSizeBytes"] = file_size_query
            
            # Build projection for field selection
            projection = self._build_projection(fields)
            
            # Execute search
            cursor = self.collection.find(query, projection).skip(skip).limit(limit)
            contents = list(cursor)
            
            logger.info(f"Advanced search found {len(contents)} contents with criteria: {search_criteria}")
            return CourseContentModel.serialize_content_list(contents)
            
        except Exception as e:
            logger.error(f"Error in advanced search: {e}")
            raise

    def _build_projection(self, fields: List[str] = None) -> Dict[str, Any]:
        """
        Build MongoDB projection for field selection
        """
        if not fields:
            return {}  # Return all fields
        
        projection = {}
        for field in fields:
            if field.startswith('-'):
                # Exclude field
                projection[field[1:]] = 0
            else:
                # Include field
                projection[field] = 1
        
        # Always include _id unless explicitly excluded
        if '_id' not in projection and '-_id' not in [f[1:] if f.startswith('-') else f for f in fields]:
            projection['_id'] = 1
        
        return projection

    def _filter_fields(self, data: Dict[str, Any], fields: List[str]) -> Dict[str, Any]:
        """
        Filter document to include only specified fields
        """
        if not fields:
            return data
        
        result = {}
        for field in fields:
            if field in data:
                result[field] = data[field]
            elif '.' in field:
                # Handle nested fields
                parts = field.split('.')
                current = data
                for part in parts:
                    if part in current:
                        current = current[part]
                    else:
                        break
                else:
                    # All parts found, add to result
                    self._set_nested_field(result, field, current)
        
        return result

    def _set_nested_field(self, obj: Dict[str, Any], path: str, value: Any):
        """
        Set nested field in object
        """
        parts = path.split('.')
        current = obj
        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]
        current[parts[-1]] = value

    # Field presets for common use cases
    FIELD_PRESETS = {
        "minimal": ["_id", "title", "section", "courseId"],
        "basic": ["_id", "title", "section", "courseTitle", "videoFilename", "fileSizeBytes"],
        "transcript": ["_id", "title", "section", "lessonTranscript", "courseTitle"],
        "full": None,  # All fields
        "list": ["_id", "title", "section", "courseTitle", "lessonCount", "videoFilename"],
        "search_results": ["_id", "title", "section", "courseTitle", "lessonTranscript", "videoFilename"]
    }

    def get_field_preset(self, preset_name: str) -> List[str]:
        """
        Get predefined field set
        """
        return self.FIELD_PRESETS.get(preset_name, None)
```

### services/course_section_assets_service.py

```
from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging

from models.course_section_assets import CourseSectionAssetsModel
from utils.validation import validate_section_assets_data, validate_object_id
from utils.etag import generate_etag, verify_etag

logger = logging.getLogger(__name__)

class CourseSectionAssetsService:
    def __init__(self, collection):
        self.collection = collection

    def get_all_assets(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        try:
            cursor = self.collection.find().skip(skip).limit(limit)
            assets_list = list(cursor)
            logger.info(f"Retrieved {len(assets_list)} course section assets")
            return CourseSectionAssetsModel.serialize_assets_list(assets_list)
        except Exception as e:
            logger.error(f"Error retrieving course section assets: {e}")
            raise

    def get_assets_by_id(self, assets_id: str) -> Optional[Dict[str, Any]]:
        try:
            if not validate_object_id(assets_id):
                return None
            assets = self.collection.find_one({"_id": ObjectId(assets_id)})
            return CourseSectionAssetsModel.serialize_assets(assets)
        except Exception as e:
            logger.error(f"Error retrieving course section assets {assets_id}: {e}")
            raise

    def get_assets_with_etag(self, assets_id: str) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        Get course section assets with its ETag
        Returns (assets_data, etag) tuple
        """
        try:
            if not validate_object_id(assets_id):
                return None, None
            
            assets = self.collection.find_one({"_id": ObjectId(assets_id)})
            if not assets:
                return None, None
            
            serialized_assets = CourseSectionAssetsModel.serialize_assets(assets)
            etag = generate_etag(assets)
            
            return serialized_assets, etag
        except Exception as e:
            logger.error(f"Error retrieving course section assets with ETag {assets_id}: {e}")
            raise

    def get_assets_by_course(self, course_id: str) -> List[Dict[str, Any]]:
        try:
            if not validate_object_id(course_id):
                return []
            cursor = self.collection.find({"courseId": ObjectId(course_id)})
            assets_list = list(cursor)
            logger.info(f"Retrieved {len(assets_list)} section assets for course {course_id}")
            return CourseSectionAssetsModel.serialize_assets_list(assets_list)
        except Exception as e:
            logger.error(f"Error retrieving section assets for course {course_id}: {e}")
            raise

    def create_assets(self, assets_data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            # Validate and clean data
            validated_data = validate_section_assets_data(assets_data)
            
            # Create assets document
            assets_doc = CourseSectionAssetsModel.create_assets(validated_data)
            
            # Insert into database
            result = self.collection.insert_one(assets_doc)
            
            # Retrieve created assets
            created_assets = self.collection.find_one({"_id": result.inserted_id})
            logger.info(f"Created course section assets with ID: {result.inserted_id}")
            
            return CourseSectionAssetsModel.serialize_assets(created_assets)
        except Exception as e:
            logger.error(f"Error creating course section assets: {e}")
            raise

    def update_assets(self, assets_id: str, assets_data: Dict[str, Any], if_match: str = None) -> tuple[Optional[Dict[str, Any]], bool]:
        """
        Update course section assets with ETag verification
        Returns (updated_assets, is_etag_match) tuple
        """
        try:
            if not validate_object_id(assets_id):
                return None, False
            
            # Get current assets data for ETag verification
            current_assets = self.collection.find_one({"_id": ObjectId(assets_id)})
            if not current_assets:
                return None, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_assets, if_match):
                logger.warning(f"ETag mismatch for course section assets {assets_id}")
                return None, False
            
            # Create update document
            update_doc = CourseSectionAssetsModel.update_assets(assets_data)
            
            if not update_doc:
                return None, True  # No changes, but ETag matches
            
            # Update in database
            result = self.collection.update_one(
                {"_id": ObjectId(assets_id)},
                {"$set": update_doc}
            )
            
            if result.modified_count == 0:
                return None, True  # No changes made, but ETag matches
            
            # Retrieve updated assets
            updated_assets = self.collection.find_one({"_id": ObjectId(assets_id)})
            logger.info(f"Updated course section assets with ID: {assets_id}")
            
            return CourseSectionAssetsModel.serialize_assets(updated_assets), True
        except Exception as e:
            logger.error(f"Error updating course section assets {assets_id}: {e}")
            raise

    def atomic_update_assets(self, assets_id: str, assets_data: Dict[str, Any], if_match: str) -> Optional[Dict[str, Any]]:
        """
        Atomic update with mandatory ETag verification
        Raises exception on ETag mismatch
        """
        updated_assets, etag_match = self.update_assets(assets_id, assets_data, if_match)
        
        if not etag_match:
            raise ValueError("ETag mismatch - resource has been modified")
        
        return updated_assets

    def delete_assets(self, assets_id: str, if_match: str = None) -> tuple[bool, bool]:
        """
        Delete course section assets with ETag verification
        Returns (deleted, is_etag_match) tuple
        """
        try:
            if not validate_object_id(assets_id):
                return False, False
            
            # Get current assets data for ETag verification
            current_assets = self.collection.find_one({"_id": ObjectId(assets_id)})
            if not current_assets:
                return False, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_assets, if_match):
                logger.warning(f"ETag mismatch for course section assets deletion {assets_id}")
                return False, False
            
            result = self.collection.delete_one({"_id": ObjectId(assets_id)})
            deleted = result.deleted_count > 0
            
            if deleted:
                logger.info(f"Deleted course section assets with ID: {assets_id}")
            
            return deleted, True
        except Exception as e:
            logger.error(f"Error deleting course section assets {assets_id}: {e}")
            raise
```

### services/course_service.py

```
from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime

from models.course import CourseModel
from utils.validation import validate_course_data, validate_object_id
from utils.etag import generate_etag, verify_etag

logger = logging.getLogger(__name__)

class CourseService:
    def __init__(self, collection):
        self.collection = collection

    def get_all_courses(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        try:
            cursor = self.collection.find().skip(skip).limit(limit)
            courses = list(cursor)
            logger.info(f"Retrieved {len(courses)} courses")
            return CourseModel.serialize_course_list(courses)
        except Exception as e:
            logger.error(f"Error retrieving courses: {e}")
            raise

    def get_course_by_id(self, course_id: str) -> Optional[Dict[str, Any]]:
        try:
            if not validate_object_id(course_id):
                return None
            course = self.collection.find_one({"_id": ObjectId(course_id)})
            return CourseModel.serialize_course(course)
        except Exception as e:
            logger.error(f"Error retrieving course {course_id}: {e}")
            raise

    def get_course_with_etag(self, course_id: str) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        Get course with its ETag
        Returns (course_data, etag) tuple
        """
        try:
            if not validate_object_id(course_id):
                return None, None
            
            course = self.collection.find_one({"_id": ObjectId(course_id)})
            if not course:
                return None, None
            
            serialized_course = CourseModel.serialize_course(course)
            etag = generate_etag(course)
            
            return serialized_course, etag
        except Exception as e:
            logger.error(f"Error retrieving course with ETag {course_id}: {e}")
            raise

    def create_course(self, course_data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            # Validate and clean data
            validated_data = validate_course_data(course_data)
            
            # Create course document
            course_doc = CourseModel.create_course(validated_data)
            
            # Insert into database
            result = self.collection.insert_one(course_doc)
            
            # Retrieve created course
            created_course = self.collection.find_one({"_id": result.inserted_id})
            logger.info(f"Created course with ID: {result.inserted_id}")
            
            return CourseModel.serialize_course(created_course)
        except Exception as e:
            logger.error(f"Error creating course: {e}")
            raise

    def update_course(self, course_id: str, course_data: Dict[str, Any], if_match: str = None) -> tuple[Optional[Dict[str, Any]], bool]:
        """
        Update course with ETag verification
        Returns (updated_course, is_etag_match) tuple
        """
        try:
            if not validate_object_id(course_id):
                return None, False
            
            # Get current course data for ETag verification
            current_course = self.collection.find_one({"_id": ObjectId(course_id)})
            if not current_course:
                return None, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_course, if_match):
                logger.warning(f"ETag mismatch for course {course_id}")
                return None, False
            
            # Create update document
            update_doc = CourseModel.update_course(course_data)
            
            if not update_doc:
                return None, True  # No changes, but ETag matches
            
            # Update in database
            result = self.collection.update_one(
                {"_id": ObjectId(course_id)},
                {"$set": update_doc}
            )
            
            if result.modified_count == 0:
                return None, True  # No changes made, but ETag matches
            
            # Retrieve updated course
            updated_course = self.collection.find_one({"_id": ObjectId(course_id)})
            logger.info(f"Updated course with ID: {course_id}")
            
            return CourseModel.serialize_course(updated_course), True
        except Exception as e:
            logger.error(f"Error updating course {course_id}: {e}")
            raise

    def atomic_update_course(self, course_id: str, course_data: Dict[str, Any], if_match: str) -> Optional[Dict[str, Any]]:
        """
        Atomic update with mandatory ETag verification
        Raises exception on ETag mismatch
        """
        updated_course, etag_match = self.update_course(course_id, course_data, if_match)
        
        if not etag_match:
            raise ValueError("ETag mismatch - resource has been modified")
        
        return updated_course

    def delete_course(self, course_id: str, if_match: str = None) -> tuple[bool, bool]:
        """
        Delete course with ETag verification
        Returns (deleted, is_etag_match) tuple
        """
        try:
            if not validate_object_id(course_id):
                return False, False
            
            # Get current course data for ETag verification
            current_course = self.collection.find_one({"_id": ObjectId(course_id)})
            if not current_course:
                return False, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_course, if_match):
                logger.warning(f"ETag mismatch for course deletion {course_id}")
                return False, False
            
            result = self.collection.delete_one({"_id": ObjectId(course_id)})
            deleted = result.deleted_count > 0
            
            if deleted:
                logger.info(f"Deleted course with ID: {course_id}")
            
            return deleted, True
        except Exception as e:
            logger.error(f"Error deleting course {course_id}: {e}")
            raise

    def search_courses(self, query: str) -> List[Dict[str, Any]]:
        try:
            cursor = self.collection.find({
                "$or": [
                    {"title": {"$regex": query, "$options": "i"}},
                    {"key": {"$regex": query, "$options": "i"}},
                    {"folderName": {"$regex": query, "$options": "i"}}
                ]
            })
            courses = list(cursor)
            logger.info(f"Found {len(courses)} courses matching query: {query}")
            return CourseModel.serialize_course_list(courses)
        except Exception as e:
            logger.error(f"Error searching courses: {e}")
            raise
```

### services/health_service.py

```
import logging
import time
from db.conn import get_database
from utils.system_info import system_collector
import os

logger = logging.getLogger(__name__)

class HealthService:
    @staticmethod
    async def get_basic_health():
        """Basic health check without detailed system info"""
        try:
            db = get_database()
            db.command('ping')
            return {
                "status": "healthy",
                "database": "connected",
                "timestamp": time.time()
            }
        except Exception as e:
            return {
                "status": "unhealthy", 
                "database": "disconnected", 
                "error": str(e),
                "timestamp": time.time()
            }

    @staticmethod
    async def get_comprehensive_health():
        """Comprehensive health check with system information"""
        try:
            # Check database connection
            db = get_database()
            db_status = "connected"
            db.command('ping')
        except Exception as e:
            db_status = f"disconnected: {str(e)}"

        # Get comprehensive system information
        system_info = system_collector.get_all_system_info()
        
        # Determine overall health status
        overall_health = "healthy"
        issues = []
        
        if "disconnected" in db_status:
            overall_health = "unhealthy"
            issues.append("database_connection")
        
        # Check critical system resources
        memory_usage = system_info.get("memory", {}).get("virtual", {}).get("usage_percent", 0)
        disk_usage = system_info.get("disk", {}).get("root", {}).get("usage_percent", 0)
        
        if memory_usage > 90:
            overall_health = "degraded"
            issues.append("high_memory_usage")
        
        if disk_usage > 90:
            overall_health = "degraded" 
            issues.append("high_disk_usage")
        
        return {
            "status": overall_health,
            "timestamp": system_info["timestamp"],
            "issues": issues,
            "database": db_status,
            "authentication": "enabled" if os.getenv("AUTH_ENABLED", "true").lower() == "true" else "disabled",
            "system": system_info
        }

    @staticmethod
    async def get_system_info():
        """Detailed system information only"""
        system_info = system_collector.get_all_system_info()
        return system_info

    @staticmethod
    async def get_database_health():
        """Database health check only"""
        try:
            db = get_database()
            # Get database stats
            db_stats = db.command("dbStats")
            
            # Get collection counts
            collections = {}
            for collection_name in db.list_collection_names():
                collections[collection_name] = db[collection_name].count_documents({})
            
            return {
                "status": "healthy",
                "database": "connected",
                "stats": {
                    "collections": collections,
                    "total_documents": db_stats.get("objects", 0),
                    "data_size_bytes": db_stats.get("dataSize", 0),
                    "storage_size_bytes": db_stats.get("storageSize", 0),
                    "index_size_bytes": db_stats.get("indexSize", 0)
                },
                "timestamp": time.time()
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "database": "disconnected",
                "error": str(e),
                "timestamp": time.time()
            }
```

### services/section_bookmark_service.py

```
from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging

from models.section_bookmark import SectionBookmarkModel
from utils.validation import validate_object_id
from utils.etag import generate_etag, verify_etag

logger = logging.getLogger(__name__)

class SectionBookmarkService:
    def __init__(self, collection):
        self.collection = collection

    def get_user_bookmarks(self, user_id: str, skip: int = 0, limit: int = 100, 
                          course_id: Optional[str] = None, is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        """Get all bookmarks for a user"""
        try:
            if not validate_object_id(user_id):
                return []
            
            query = {"userId": ObjectId(user_id)}
    
            # Add isActive to query only if provided
            if is_active is not None:
                query["isActive"] = is_active
            
            if course_id and validate_object_id(course_id):
                query["courseId"] = ObjectId(course_id)
            
            cursor = self.collection.find(query).sort("updatedAt", -1).skip(skip).limit(limit)
            bookmarks = list(cursor)
            
            logger.info(f"Retrieved {len(bookmarks)} bookmarks for user {user_id}")
            return SectionBookmarkModel.serialize_bookmark_list(bookmarks)
        except Exception as e:
            logger.error(f"Error retrieving bookmarks for user {user_id}: {e}")
            raise

    def get_bookmark_by_id(self, bookmark_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get specific bookmark by ID (user-scoped)"""
        try:
            if not validate_object_id(bookmark_id) or not validate_object_id(user_id):
                return None
            
            bookmark = self.collection.find_one({
                "_id": ObjectId(bookmark_id),
                "userId": ObjectId(user_id)
            })
            
            return SectionBookmarkModel.serialize_bookmark(bookmark)
        except Exception as e:
            logger.error(f"Error retrieving bookmark {bookmark_id} for user {user_id}: {e}")
            raise

    def get_bookmark_with_etag(self, bookmark_id: str, user_id: str) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        """Get bookmark with its ETag"""
        try:
            if not validate_object_id(bookmark_id) or not validate_object_id(user_id):
                return None, None
            
            bookmark = self.collection.find_one({
                "_id": ObjectId(bookmark_id),
                "userId": ObjectId(user_id)
            })
            
            if not bookmark:
                return None, None
            
            serialized_bookmark = SectionBookmarkModel.serialize_bookmark(bookmark)
            etag = generate_etag(bookmark)
            
            return serialized_bookmark, etag
        except Exception as e:
            logger.error(f"Error retrieving bookmark with ETag {bookmark_id}: {e}")
            raise

    def create_bookmark(self, bookmark_data: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        """Create a new bookmark"""
        try:
            # Validate required fields
            required_fields = ["userId", "courseId", "sectionId"]
            for field in required_fields:
                if field not in bookmark_data:
                    raise ValueError(f"Missing required field: {field}")
                if not validate_object_id(bookmark_data[field]):
                    raise ValueError(f"Invalid {field} format")
            
            # Check if bookmark already exists for this user and section
            existing_bookmark = self.collection.find_one({
                "userId": ObjectId(bookmark_data["userId"]),
                "sectionId": ObjectId(bookmark_data["sectionId"]),
                "isActive": True
            })
            
            if existing_bookmark:
                raise ValueError("Bookmark already exists for this section")
            
            # Create bookmark document
            bookmark_doc = SectionBookmarkModel.create_bookmark(bookmark_data, user_id)
            
            # Insert into database
            result = self.collection.insert_one(bookmark_doc)
            
            # Retrieve created bookmark
            created_bookmark = self.collection.find_one({"_id": result.inserted_id})
            logger.info(f"Created bookmark with ID: {result.inserted_id} for user {user_id}")
            
            return SectionBookmarkModel.serialize_bookmark(created_bookmark)
        except Exception as e:
            logger.error(f"Error creating bookmark: {e}")
            raise

    def update_bookmark(self, bookmark_id: str, bookmark_data: Dict[str, Any], 
                       user_id: str, if_match: str = None) -> tuple[Optional[Dict[str, Any]], bool]:
        """Update bookmark with ETag verification"""
        try:
            
            if not validate_object_id(bookmark_id) or not validate_object_id(user_id):
                return None, False
            
            # Get current bookmark data for ETag verification
            current_bookmark = self.collection.find_one({
                "_id": ObjectId(bookmark_id),
                "userId": ObjectId(user_id)
            })
            print( bookmark_id + " - " + user_id)
            if not current_bookmark:
                return None, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_bookmark, if_match):
                logger.warning(f"ETag mismatch for bookmark {bookmark_id}")
                return None, False
            
            # Create update document
            update_doc = SectionBookmarkModel.update_bookmark(bookmark_data, user_id)
            
            if not update_doc:
                return None, True  # No changes, but ETag matches
            
            # Update in database
            result = self.collection.update_one(
                {
                    "_id": ObjectId(bookmark_id),
                    "userId": ObjectId(user_id)
                },
                {"$set": update_doc}
            )
            
            if result.modified_count == 0:
                return None, True  # No changes made, but ETag matches
            
            # Retrieve updated bookmark
            updated_bookmark = self.collection.find_one({"_id": ObjectId(bookmark_id)})
            logger.info(f"Updated bookmark with ID: {bookmark_id}")
            
            return SectionBookmarkModel.serialize_bookmark(updated_bookmark), True
        except Exception as e:
            logger.error(f"Error updating bookmark {bookmark_id}: {e}")
            raise

    def atomic_update_bookmark(self, bookmark_id: str, bookmark_data: Dict[str, Any], 
                              user_id: str, if_match: str) -> Optional[Dict[str, Any]]:
        """Atomic update with mandatory ETag verification"""
        updated_bookmark, etag_match = self.update_bookmark(bookmark_id, bookmark_data, user_id, if_match)
        
        if not etag_match:
            raise ValueError("ETag mismatch - resource has been modified")
        
        return updated_bookmark

    def delete_bookmark(self, bookmark_id: str, user_id: str, if_match: str = None) -> tuple[bool, bool]:
        """Soft delete bookmark with ETag verification"""
        try:
            if not validate_object_id(bookmark_id) or not validate_object_id(user_id):
                return False, False
            
            # Get current bookmark data for ETag verification
            current_bookmark = self.collection.find_one({
                "_id": ObjectId(bookmark_id),
                "userId": ObjectId(user_id)
            })
            
            if not current_bookmark:
                return False, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_bookmark, if_match):
                logger.warning(f"ETag mismatch for bookmark deletion {bookmark_id}")
                return False, False
            
            # Soft delete by setting isActive to False
            result = self.collection.update_one(
                {
                    "_id": ObjectId(bookmark_id),
                    "userId": ObjectId(user_id)
                },
                {
                    "$set": {
                        "isActive": False,
                        "updatedAt": datetime.utcnow(),
                        "updatedBy": ObjectId(user_id)
                    }
                }
            )
            
            deleted = result.modified_count > 0
            
            if deleted:
                logger.info(f"Soft deleted bookmark with ID: {bookmark_id}")
            
            return deleted, True
        except Exception as e:
            logger.error(f"Error deleting bookmark {bookmark_id}: {e}")
            raise

    def hard_delete_bookmark(self, bookmark_id: str, user_id: str, if_match: str = None) -> tuple[bool, bool]:
        """Permanently delete bookmark with ETag verification"""
        try:

            result = self.collection.delete_one({
                "_id": ObjectId(bookmark_id)
            })
            
            deleted = result.deleted_count > 0
            
            if deleted:
                logger.info(f"Hard deleted bookmark with ID: {bookmark_id}")
            
            return deleted, True
            # if not validate_object_id(bookmark_id) or not validate_object_id(user_id):
            #     return False, False
            
            # # Get current bookmark data for ETag verification
            # current_bookmark = self.collection.find_one({
            #     "_id": ObjectId(bookmark_id),
            #     "userId": ObjectId(user_id)
            # })
            
            # if not current_bookmark:
            #     return False, False
            
            # # Verify ETag if provided
            # if if_match and not verify_etag(current_bookmark, if_match):
            #     logger.warning(f"ETag mismatch for bookmark hard deletion {bookmark_id}")
            #     return False, False
            
            # result = self.collection.delete_one({
            #     "_id": ObjectId(bookmark_id),
            #     "userId": ObjectId(user_id)
            # })
            
            # deleted = result.deleted_count > 0
            
            # if deleted:
            #     logger.info(f"Hard deleted bookmark with ID: {bookmark_id}")
            
            # return deleted, True
        except Exception as e:
            logger.error(f"Error hard deleting bookmark {bookmark_id}: {e}")
            raise

    def search_bookmarks(self, user_id: str, query: str, tags: List[str] = None,
                        course_id: Optional[str] = None, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """Search bookmarks by title, notes, or tags"""
        try:
            if not validate_object_id(user_id):
                return []
            
            search_conditions = [{"userId": ObjectId(user_id), "isActive": True}]
            
            if query:
                search_conditions.append({
                    "$or": [
                        {"title": {"$regex": query, "$options": "i"}},
                        {"notes": {"$regex": query, "$options": "i"}}
                    ]
                })
            
            if tags:
                search_conditions.append({"tags": {"$in": tags}})
            
            if course_id and validate_object_id(course_id):
                search_conditions.append({"courseId": ObjectId(course_id)})
            
            # Combine conditions with AND logic
            final_query = {"$and": search_conditions} if len(search_conditions) > 1 else search_conditions[0]
            
            cursor = self.collection.find(final_query).sort("updatedAt", -1).skip(skip).limit(limit)
            bookmarks = list(cursor)
            
            logger.info(f"Found {len(bookmarks)} bookmarks matching search criteria for user {user_id}")
            return SectionBookmarkModel.serialize_bookmark_list(bookmarks)
        except Exception as e:
            logger.error(f"Error searching bookmarks: {e}")
            raise

    def get_bookmarks_by_section(self, user_id: str, section_id: str) -> List[Dict[str, Any]]:
        """Get all bookmarks for a specific section"""
        try:
            if not validate_object_id(user_id) or not validate_object_id(section_id):
                return []
            
            cursor = self.collection.find({
                "userId": ObjectId(user_id),
                "sectionId": ObjectId(section_id),
                "isActive": True
            }).sort("createdAt", -1)
            
            bookmarks = list(cursor)
            return SectionBookmarkModel.serialize_bookmark_list(bookmarks)
        except Exception as e:
            logger.error(f"Error retrieving bookmarks for section {section_id}: {e}")
            raise

    def get_bookmark_stats(self, user_id: str) -> Dict[str, Any]:
        """Get bookmark statistics for a user"""
        try:
            if not validate_object_id(user_id):
                return {}
            
            total_bookmarks = self.collection.count_documents({
                "userId": ObjectId(user_id),
                "isActive": True
            })
            
            # Bookmarks by course
            course_stats = list(self.collection.aggregate([
                {"$match": {"userId": ObjectId(user_id), "isActive": True}},
                {"$group": {"_id": "$courseId", "count": {"$sum": 1}}}
            ]))
            
            # Recent bookmarks (last 7 days)
            week_ago = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
            week_ago = week_ago.replace(day=week_ago.day-7)
            
            recent_bookmarks = self.collection.count_documents({
                "userId": ObjectId(user_id),
                "isActive": True,
                "createdAt": {"$gte": week_ago}
            })
            
            return {
                "total_bookmarks": total_bookmarks,
                "bookmarks_by_course": [
                    {"courseId": str(stat["_id"]), "count": stat["count"]} 
                    for stat in course_stats
                ],
                "recent_bookmarks_7_days": recent_bookmarks
            }
        except Exception as e:
            logger.error(f"Error getting bookmark stats for user {user_id}: {e}")
            raise
```

### social_auth/init.py

```
# social_auth/__init__.py  
# Empty file to make social_auth a Python package
```

### social_auth/service.py

```
import os
import httpx
from typing import Dict, Any, Optional
import logging
from urllib.parse import urlencode

logger = logging.getLogger(__name__)

class GoogleAuthService:
    def __init__(self):
        self.client_id = os.getenv("GOOGLE_OAUTH_CLIENT_ID")
        self.client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET")
        self.redirect_uri = os.getenv("GOOGLE_OAUTH_REDIRECT_URI", "http://192.168.1.8:8000/api/v1/auth/google/callback")
        
        if not self.client_id or not self.client_secret:
            logger.warning("Google OAuth credentials not configured")

    def get_authorization_url(self, state: str) -> str:
        """Generate Google OAuth authorization URL"""
        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "scope": "openid email profile",
            "redirect_uri": self.redirect_uri,
            "state": state,
            "access_type": "offline",
            "prompt": "consent"
        }
        
        return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"

    async def exchange_code_for_token(self, code: str) -> Optional[Dict[str, Any]]:
        """Exchange authorization code for access token"""
        try:
            async with httpx.AsyncClient() as client:
                # Get access token
                token_response = await client.post(
                    "https://oauth2.googleapis.com/token",
                    data={
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "code": code,
                        "grant_type": "authorization_code",
                        "redirect_uri": self.redirect_uri
                    }
                )
                
                token_data = token_response.json()
                
                if token_response.status_code != 200:
                    logger.error(f"Token exchange failed: {token_data}")
                    return None

                # Get user info
                userinfo_response = await client.get(
                    "https://www.googleapis.com/oauth2/v3/userinfo",
                    headers={"Authorization": f"Bearer {token_data['access_token']}"}
                )
                
                userinfo = userinfo_response.json()
                
                if userinfo_response.status_code != 200:
                    logger.error(f"User info fetch failed: {userinfo}")
                    return None

                # Combine token and user info
                return {
                    "provider": "google",
                    "id": userinfo["sub"],
                    "email": userinfo["email"],
                    "name": userinfo.get("name", ""),
                    "first_name": userinfo.get("given_name", ""),
                    "last_name": userinfo.get("family_name", ""),
                    "picture": userinfo.get("picture", ""),
                    "locale": userinfo.get("locale", ""),
                    "access_token": token_data.get("access_token"),
                    "refresh_token": token_data.get("refresh_token"),
                    "id_token": token_data.get("id_token")
                }
                
        except Exception as e:
            logger.error(f"Error in Google OAuth flow: {e}")
            return None

class OpenIDAuthService:
    def __init__(self):
        # Can be extended for other OpenID providers
        self.providers = {
            "google": GoogleAuthService()
        }

    async def authenticate(self, provider: str, code: str) -> Optional[Dict[str, Any]]:
        """Authenticate with specified OpenID provider"""
        if provider not in self.providers:
            logger.error(f"Unsupported provider: {provider}")
            return None
            
        auth_service = self.providers[provider]
        return await auth_service.exchange_code_for_token(code)

    def get_authorization_url(self, provider: str, state: str) -> Optional[str]:
        """Get authorization URL for specified provider"""
        if provider not in self.providers:
            return None
            
        auth_service = self.providers[provider]
        return auth_service.get_authorization_url(state)
```

### utils/device_detection.py

```
import re
from typing import Dict, Any
from fastapi import Request

class DeviceDetection:
    """Utility class for detecting device information from user agent"""
    
    @staticmethod
    def detect_device_info(request: Request) -> Dict[str, Any]:
        """Extract device information from request"""
        user_agent = request.headers.get("user-agent", "")
        x_forwarded_for = request.headers.get("x-forwarded-for")
        real_ip = request.headers.get("x-real-ip")
        
        # Get client IP
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(",")[0]
        elif real_ip:
            ip_address = real_ip
        else:
            ip_address = request.client.host if request.client else "unknown"
        
        # Detect platform
        platform = DeviceDetection._detect_platform(user_agent)
        
        # Detect browser
        browser = DeviceDetection._detect_browser(user_agent)
        
        # Detect device type
        device_type = DeviceDetection._detect_device_type(user_agent)
        
        return {
            "platform": platform,
            "browser": browser,
            "deviceType": device_type,
            "userAgent": user_agent,
            "ipAddress": ip_address,
            "isMobile": "mobile" in device_type.lower(),
            "isTablet": "tablet" in device_type.lower(),
            "isDesktop": "desktop" in device_type.lower()
        }
    
    @staticmethod
    def _detect_platform(user_agent: str) -> str:
        """Detect operating system/platform from user agent"""
        user_agent_lower = user_agent.lower()
        
        if "windows" in user_agent_lower:
            return "Windows"
        elif "mac os" in user_agent_lower or "macos" in user_agent_lower:
            return "macOS"
        elif "linux" in user_agent_lower:
            return "Linux"
        elif "android" in user_agent_lower:
            return "Android"
        elif "ios" in user_agent_lower or "iphone" in user_agent_lower or "ipad" in user_agent_lower:
            return "iOS"
        elif "chrome os" in user_agent_lower:
            return "Chrome OS"
        else:
            return "Unknown"
    
    @staticmethod
    def _detect_browser(user_agent: str) -> str:
        """Detect browser from user agent"""
        user_agent_lower = user_agent.lower()
        
        if "chrome" in user_agent_lower and "edg" not in user_agent_lower:
            return "Chrome"
        elif "firefox" in user_agent_lower:
            return "Firefox"
        elif "safari" in user_agent_lower and "chrome" not in user_agent_lower:
            return "Safari"
        elif "edg" in user_agent_lower:
            return "Edge"
        elif "opera" in user_agent_lower:
            return "Opera"
        else:
            return "Unknown"
    
    @staticmethod
    def _detect_device_type(user_agent: str) -> str:
        """Detect device type from user agent"""
        user_agent_lower = user_agent.lower()
        
        # Mobile detection
        mobile_patterns = [
            r'mobile', r'android', r'iphone', r'ipod', r'blackberry',
            r'webos', r'windows phone', r'samsung', r'lg', r'nexus'
        ]
        
        # Tablet detection  
        tablet_patterns = [
            r'ipad', r'tablet', r'kindle', r'silk', r'playbook'
        ]
        
        for pattern in mobile_patterns:
            if re.search(pattern, user_agent_lower):
                return "Mobile"
        
        for pattern in tablet_patterns:
            if re.search(pattern, user_agent_lower):
                return "Tablet"
        
        # If no mobile/tablet patterns found, assume desktop
        return "Desktop"
```

### utils/etag.py

```
import hashlib
import json
from typing import Any, Dict
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

def generate_etag(data: Dict[str, Any]) -> str:
    """
    Generate ETag from document data
    Uses a combination of document content and updatedAt timestamp
    """
    try:
        # Create a stable representation of the data
        etag_data = {
            "content": {k: v for k, v in data.items() if k not in ['_id', 'createdAt', 'updatedAt']},
            "updatedAt": data.get('updatedAt', '').isoformat() if isinstance(data.get('updatedAt'), datetime) else str(data.get('updatedAt', ''))
        }
        
        # Convert to JSON string and generate hash
        etag_string = json.dumps(etag_data, sort_keys=True, default=str)
        etag = hashlib.md5(etag_string.encode('utf-8')).hexdigest()
        
        return f'"{etag}"'
    except Exception as e:
        logger.error(f"Error generating ETag: {e}")
        return '"fallback-etag"'

def verify_etag(current_data: Dict[str, Any], if_match: str) -> bool:
    """
    Verify if the provided ETag matches the current data
    """
    if not if_match:
        return False
    
    current_etag = generate_etag(current_data)
    
    # Remove quotes if present
    if_match_clean = if_match.strip('"')
    current_etag_clean = current_etag.strip('"')
    
    return if_match_clean == current_etag_clean

def extract_etag(if_match_header: str) -> str:
    """
    Extract ETag value from If-Match header
    """
    if not if_match_header:
        return ""
    
    # Remove 'W/' prefix for weak validation and quotes
    etag = if_match_header.strip()
    if etag.startswith('W/"'):
        etag = etag[3:-1]
    elif etag.startswith('"'):
        etag = etag[1:-1]
    
    return etag

def verify_if_none_match(current_data: Dict[str, Any], if_none_match: str) -> bool:
    """
    Verify If-None-Match header for conditional GET requests
    Returns True if the resource should be considered not modified
    """
    if not if_none_match:
        return False
    
    current_etag = generate_etag(current_data)
    current_etag_clean = current_etag.strip('"')
    
    # Handle '*' wildcard - always consider as not modified
    if if_none_match.strip() == '*':
        return True
    
    # Handle multiple ETags (comma-separated)
    etags = [etag.strip().strip('"') for etag in if_none_match.split(',')]
    
    # Check if current ETag matches any of the provided ETags
    return current_etag_clean in etags
```

### utils/init.py

```

```

### utils/system_info.py

```
import psutil
import platform
import socket
import time
import os
import sys
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import logging
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

class SystemInfoCollector:
    def __init__(self):
        self.start_time = time.time()
        self.executor = ThreadPoolExecutor(max_workers=5)

    def get_all_system_info(self) -> Dict[str, Any]:
        """
        Collect comprehensive system information
        """
        try:
            with ThreadPoolExecutor() as executor:
                # Run collection in parallel for better performance
                cpu_future = executor.submit(self.get_cpu_info)
                memory_future = executor.submit(self.get_memory_info)
                disk_future = executor.submit(self.get_disk_info)
                network_future = executor.submit(self.get_network_info)
                system_future = executor.submit(self.get_system_info)
                process_future = executor.submit(self.get_process_info)
                docker_future = executor.submit(self.get_docker_info)
                gpu_future = executor.submit(self.get_gpu_info)
                
                # Collect results
                system_info = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "uptime": self.get_uptime(),
                    "system": system_future.result(),
                    "cpu": cpu_future.result(),
                    "memory": memory_future.result(),
                    "disk": disk_future.result(),
                    "network": network_future.result(),
                    "process": process_future.result(),
                    "docker": docker_future.result(),
                    "gpu": gpu_future.result(),
                    "python": self.get_python_info(),
                    "application": self.get_application_info()
                }
            
            return system_info
            
        except Exception as e:
            logger.error(f"Error collecting system info: {e}")
            return self.get_basic_system_info()

    def get_basic_system_info(self) -> Dict[str, Any]:
        """Fallback basic system info"""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "uptime": self.get_uptime(),
            "system": {
                "platform": platform.platform(),
                "hostname": socket.gethostname(),
                "error": "Detailed system info unavailable"
            },
            "application": self.get_application_info()
        }

    def get_cpu_info(self) -> Dict[str, Any]:
        """Get comprehensive CPU information"""
        try:
            # CPU times
            cpu_times = psutil.cpu_times()
            cpu_times_percent = psutil.cpu_times_percent(interval=0.1)
            
            # CPU stats
            cpu_stats = psutil.cpu_stats()
            
            # CPU frequency
            try:
                cpu_freq = psutil.cpu_freq()
                current_freq = cpu_freq.current if cpu_freq else None
                max_freq = cpu_freq.max if cpu_freq else None
            except:
                current_freq = None
                max_freq = None
            
            return {
                "physical_cores": psutil.cpu_count(logical=False),
                "logical_cores": psutil.cpu_count(logical=True),
                "usage_percent": psutil.cpu_percent(interval=0.1),
                "usage_per_core": psutil.cpu_percent(interval=0.1, percpu=True),
                "times": {
                    "user": cpu_times.user,
                    "system": cpu_times.system,
                    "idle": cpu_times.idle,
                    "nice": getattr(cpu_times, 'nice', 0),
                    "iowait": getattr(cpu_times, 'iowait', 0),
                    "irq": getattr(cpu_times, 'irq', 0),
                    "softirq": getattr(cpu_times, 'softirq', 0),
                    "steal": getattr(cpu_times, 'steal', 0),
                    "guest": getattr(cpu_times, 'guest', 0)
                },
                "times_percent": {
                    "user": getattr(cpu_times_percent, 'user', 0),
                    "system": getattr(cpu_times_percent, 'system', 0),
                    "idle": getattr(cpu_times_percent, 'idle', 0)
                },
                "stats": {
                    "ctx_switches": cpu_stats.ctx_switches,
                    "interrupts": cpu_stats.interrupts,
                    "soft_interrupts": cpu_stats.soft_interrupts,
                    "syscalls": cpu_stats.syscalls
                },
                "frequency": {
                    "current_mhz": current_freq,
                    "max_mhz": max_freq
                },
                "load_average": self.get_load_average()
            }
        except Exception as e:
            logger.error(f"Error getting CPU info: {e}")
            return {"error": str(e)}

    def get_memory_info(self) -> Dict[str, Any]:
        """Get comprehensive memory information"""
        try:
            virtual_memory = psutil.virtual_memory()
            swap_memory = psutil.swap_memory()
            
            return {
                "virtual": {
                    "total_bytes": virtual_memory.total,
                    "available_bytes": virtual_memory.available,
                    "used_bytes": virtual_memory.used,
                    "free_bytes": virtual_memory.free,
                    "usage_percent": virtual_memory.percent,
                    "buffers": getattr(virtual_memory, 'buffers', 0),
                    "cached": getattr(virtual_memory, 'cached', 0),
                    "shared": getattr(virtual_memory, 'shared', 0)
                },
                "swap": {
                    "total_bytes": swap_memory.total,
                    "used_bytes": swap_memory.used,
                    "free_bytes": swap_memory.free,
                    "usage_percent": swap_memory.percent,
                    "sin": swap_memory.sin,
                    "sout": swap_memory.sout
                },
                "human_readable": {
                    "virtual_total": self._bytes_to_human(virtual_memory.total),
                    "virtual_used": self._bytes_to_human(virtual_memory.used),
                    "virtual_available": self._bytes_to_human(virtual_memory.available),
                    "swap_total": self._bytes_to_human(swap_memory.total),
                    "swap_used": self._bytes_to_human(swap_memory.used)
                }
            }
        except Exception as e:
            logger.error(f"Error getting memory info: {e}")
            return {"error": str(e)}

    def get_disk_info(self) -> Dict[str, Any]:
        """Get comprehensive disk information"""
        try:
            disk_usage = psutil.disk_usage('/')
            disk_io = psutil.disk_io_counters()
            partitions = []
            
            for partition in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    partitions.append({
                        "device": partition.device,
                        "mountpoint": partition.mountpoint,
                        "fstype": partition.fstype,
                        "opts": partition.opts,
                        "total_bytes": usage.total,
                        "used_bytes": usage.used,
                        "free_bytes": usage.free,
                        "usage_percent": usage.percent
                    })
                except Exception as e:
                    partitions.append({
                        "device": partition.device,
                        "mountpoint": partition.mountpoint,
                        "error": str(e)
                    })
            
            disk_info = {
                "partitions": partitions,
                "root": {
                    "total_bytes": disk_usage.total,
                    "used_bytes": disk_usage.used,
                    "free_bytes": disk_usage.free,
                    "usage_percent": disk_usage.percent
                },
                "human_readable": {
                    "root_total": self._bytes_to_human(disk_usage.total),
                    "root_used": self._bytes_to_human(disk_usage.used),
                    "root_free": self._bytes_to_human(disk_usage.free)
                }
            }
            
            if disk_io:
                disk_info["io"] = {
                    "read_count": disk_io.read_count,
                    "write_count": disk_io.write_count,
                    "read_bytes": disk_io.read_bytes,
                    "write_bytes": disk_io.write_bytes,
                    "read_time": disk_io.read_time,
                    "write_time": disk_io.write_time
                }
            
            return disk_info
        except Exception as e:
            logger.error(f"Error getting disk info: {e}")
            return {"error": str(e)}

    def get_network_info(self) -> Dict[str, Any]:
        """Get comprehensive network information"""
        try:
            net_io = psutil.net_io_counters()
            net_connections = psutil.net_connections()
            net_if_addrs = psutil.net_if_addrs()
            net_if_stats = psutil.net_if_stats()
            
            interfaces = {}
            for interface, addrs in net_if_addrs.items():
                interfaces[interface] = {
                    "addresses": [
                        {
                            "family": str(addr.family),
                            "address": addr.address,
                            "netmask": addr.netmask,
                            "broadcast": addr.broadcast
                        } for addr in addrs
                    ],
                    "stats": {
                        "is_up": net_if_stats[interface].isup,
                        "duplex": net_if_stats[interface].duplex,
                        "speed_mbps": net_if_stats[interface].speed,
                        "mtu": net_if_stats[interface].mtu
                    } if interface in net_if_stats else {}
                }
            
            network_info = {
                "interfaces": interfaces,
                "connections_count": len(net_connections)
            }
            
            if net_io:
                network_info["io"] = {
                    "bytes_sent": net_io.bytes_sent,
                    "bytes_recv": net_io.bytes_recv,
                    "packets_sent": net_io.packets_sent,
                    "packets_recv": net_io.packets_recv,
                    "errin": net_io.errin,
                    "errout": net_io.errout,
                    "dropin": net_io.dropin,
                    "dropout": net_io.dropout
                }
            
            return network_info
        except Exception as e:
            logger.error(f"Error getting network info: {e}")
            return {"error": str(e)}

    def get_system_info(self) -> Dict[str, Any]:
        """Get system information"""
        try:
            boot_time = datetime.fromtimestamp(psutil.boot_time())
            
            return {
                "platform": platform.platform(),
                "system": platform.system(),
                "node_name": platform.node(),
                "release": platform.release(),
                "version": platform.version(),
                "machine": platform.machine(),
                "processor": platform.processor(),
                "architecture": platform.architecture(),
                "hostname": socket.gethostname(),
                "ip_address": socket.gethostbyname(socket.gethostname()),
                "boot_time": boot_time.isoformat(),
                "boot_time_ago": str(datetime.now() - boot_time),
                "users": [user._asdict() for user in psutil.users()]
            }
        except Exception as e:
            logger.error(f"Error getting system info: {e}")
            return {"error": str(e)}

    def get_process_info(self) -> Dict[str, Any]:
        """Get process information for the current application"""
        try:
            process = psutil.Process()
            with process.oneshot():
                memory_info = process.memory_info()
                memory_full_info = process.memory_full_info()
                cpu_times = process.cpu_times()
                io_counters = process.io_counters()
                num_fds = process.num_fds() if hasattr(process, 'num_fds') else None
                num_ctx_switches = process.num_ctx_switches()
                
                return {
                    "pid": process.pid,
                    "name": process.name(),
                    "status": process.status(),
                    "create_time": datetime.fromtimestamp(process.create_time()).isoformat(),
                    "cpu": {
                        "percent": process.cpu_percent(),
                        "times": {
                            "user": cpu_times.user,
                            "system": cpu_times.system,
                            "children_user": getattr(cpu_times, 'children_user', 0),
                            "children_system": getattr(cpu_times, 'children_system', 0)
                        }
                    },
                    "memory": {
                        "rss_bytes": memory_info.rss,
                        "vms_bytes": memory_info.vms,
                        "shared_bytes": memory_info.shared,
                        "text_bytes": memory_info.text,
                        "lib_bytes": memory_info.lib,
                        "data_bytes": memory_info.data,
                        "dirty_bytes": memory_info.dirty,
                        "uss_bytes": getattr(memory_full_info, 'uss', 0),
                        "pss_bytes": getattr(memory_full_info, 'pss', 0),
                        "swap_bytes": getattr(memory_full_info, 'swap', 0)
                    },
                    "io": {
                        "read_count": io_counters.read_count,
                        "write_count": io_counters.write_count,
                        "read_bytes": io_counters.read_bytes,
                        "write_bytes": io_counters.write_bytes
                    } if io_counters else {},
                    "context_switches": {
                        "voluntary": num_ctx_switches.voluntary,
                        "involuntary": num_ctx_switches.involuntary
                    },
                    "num_threads": process.num_threads(),
                    "num_fds": num_fds,
                    "open_files": len(process.open_files()),
                    "connections": len(process.connections())
                }
        except Exception as e:
            logger.error(f"Error getting process info: {e}")
            return {"error": str(e)}

    def get_docker_info(self) -> Dict[str, Any]:
        """Get Docker container information if running in container"""
        try:
            # Check if running in Docker
            if not os.path.exists('/.dockerenv'):
                return {"running_in_docker": False}
            
            docker_info = {"running_in_docker": True}
            
            # Try to get container info from environment
            container_id = os.getenv('HOSTNAME')
            if container_id:
                docker_info["container_id"] = container_id
            
            # Try to get more info from /proc/1/cgroup
            try:
                with open('/proc/1/cgroup', 'r') as f:
                    cgroup_content = f.read()
                    if 'docker' in cgroup_content:
                        docker_info["cgroup_info"] = "docker_container"
            except:
                pass
            
            return docker_info
        except Exception as e:
            logger.error(f"Error getting Docker info: {e}")
            return {"running_in_docker": False, "error": str(e)}

    def get_gpu_info(self) -> Dict[str, Any]:
        """Get GPU information if available"""
        try:
            gpu_info = {"available": False}
            
            # Try nvidia-smi first
            try:
                result = subprocess.run([
                    'nvidia-smi', 
                    '--query-gpu=index,name,memory.total,memory.used,memory.free,temperature.gpu,utilization.gpu,utilization.memory',
                    '--format=csv,noheader,nounits'
                ], capture_output=True, text=True, timeout=10)
                
                if result.returncode == 0:
                    gpu_info["available"] = True
                    gpu_info["vendor"] = "nvidia"
                    gpus = []
                    
                    for line in result.stdout.strip().split('\n'):
                        if line.strip():
                            parts = [part.strip() for part in line.split(',')]
                            if len(parts) >= 8:
                                gpus.append({
                                    "index": int(parts[0]),
                                    "name": parts[1],
                                    "memory_total_mb": int(parts[2]),
                                    "memory_used_mb": int(parts[3]),
                                    "memory_free_mb": int(parts[4]),
                                    "temperature_c": int(parts[5]),
                                    "utilization_gpu_percent": int(parts[6]),
                                    "utilization_memory_percent": int(parts[7])
                                })
                    
                    gpu_info["gpus"] = gpus
                    return gpu_info
            except (subprocess.TimeoutExpired, subprocess.SubprocessError, FileNotFoundError):
                pass
            
            # Try AMD ROCm
            try:
                if os.path.exists('/dev/kfd'):
                    gpu_info["available"] = True
                    gpu_info["vendor"] = "amd"
                    gpu_info["note"] = "AMD GPU detected via ROCm"
            except:
                pass
            
            return gpu_info
        except Exception as e:
            logger.error(f"Error getting GPU info: {e}")
            return {"available": False, "error": str(e)}

    def get_python_info(self) -> Dict[str, Any]:
        """Get Python runtime information"""
        return {
            "version": platform.python_version(),
            "implementation": platform.python_implementation(),
            "compiler": platform.python_compiler(),
            "build": platform.python_build(),
            "executable": sys.executable,
            "path": sys.path
        }

    def get_application_info(self) -> Dict[str, Any]:
        """Get application-specific information"""
        return {
            "uptime_seconds": self.get_uptime(),
            "uptime_human": str(timedelta(seconds=self.get_uptime())),
            "start_time": datetime.fromtimestamp(self.start_time).isoformat(),
            "current_time": datetime.utcnow().isoformat()
        }

    def get_uptime(self) -> float:
        """Get application uptime in seconds"""
        return time.time() - self.start_time

    def get_load_average(self) -> List[float]:
        """Get system load average"""
        try:
            return os.getloadavg()
        except:
            return [0, 0, 0]

    def _bytes_to_human(self, bytes_value: int) -> str:
        """Convert bytes to human-readable format"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_value < 1024.0:
                return f"{bytes_value:.2f} {unit}"
            bytes_value /= 1024.0
        return f"{bytes_value:.2f} PB"

# Global instance
system_collector = SystemInfoCollector()
```

### utils/validation.py

```
import logging
from bson import ObjectId
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

def validate_object_id(obj_id: str) -> bool:
    """Validate if string is a valid ObjectId"""
    try:
        return ObjectId.is_valid(obj_id)
    except Exception:
        return False

def convert_object_ids(data: Dict[str, Any]) -> Dict[str, Any]:
    """Convert string ObjectIds to actual ObjectIds in nested data"""
    result = {}
    for key, value in data.items():
        if key.endswith('Id') and isinstance(value, str) and validate_object_id(value):
            result[key] = ObjectId(value)
        elif isinstance(value, dict):
            result[key] = convert_object_ids(value)
        elif isinstance(value, list):
            result[key] = [convert_object_ids(item) if isinstance(item, dict) else item for item in value]
        else:
            result[key] = value
    return result

def validate_course_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and clean course data"""
    required_fields = ['key', 'title', 'folderName', 'sizeBytes', 'sectionCount', 'totalVideos']
    
    for field in required_fields:
        if field not in data:
            raise ValueError(f"Missing required field: {field}")
    
    # Ensure proper types
    if not isinstance(data['sizeBytes'], int) or data['sizeBytes'] < 0:
        raise ValueError("sizeBytes must be a positive integer")
    
    if not isinstance(data['sectionCount'], int) or data['sectionCount'] < 0:
        raise ValueError("sectionCount must be a positive integer")
    
    if not isinstance(data['totalVideos'], int) or data['totalVideos'] < 0:
        raise ValueError("totalVideos must be a positive integer")
    
    # Set defaults for optional fields
    data.setdefault('courseDescription', '')
    data.setdefault('courseDescriptionQandA', '')
    data.setdefault('courseImg', '')
    data.setdefault('courseThumb', '')
    data.setdefault('isYouTube', False)
    data.setdefault('youTubePlayListURL', '')
    data.setdefault('courseAssets', [])
    
    # Validate courseAssets structure
    for asset in data['courseAssets']:
        if not isinstance(asset, dict) or 'filename' not in asset or 'filetype' not in asset:
            raise ValueError("Invalid course asset structure")
    
    return data

def validate_course_content_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and clean course content data"""
    required_fields = ['courseTitle', 'title', 'section', 'videoFilename', 'fileSizeBytes', 'lessonCount', 'courseId']
    
    for field in required_fields:
        if field not in data:
            raise ValueError(f"Missing required field: {field}")
    
    # Validate courseId
    if not validate_object_id(data['courseId']):
        raise ValueError("Invalid courseId")
    
    # Ensure proper types
    if not isinstance(data['fileSizeBytes'], int) or data['fileSizeBytes'] < 0:
        raise ValueError("fileSizeBytes must be a positive integer")
    
    if not isinstance(data['lessonCount'], int) or data['lessonCount'] < 0:
        raise ValueError("lessonCount must be a positive integer")
    
    # Set defaults for optional fields
    data.setdefault('lessonDescription', '')
    data.setdefault('lessonImg', '')
    data.setdefault('topicThumb', '')
    data.setdefault('lessonTranscript', '')
    data.setdefault('sectionDocs', 0)
    data.setdefault('sectionPDF', 0)
    data.setdefault('sectionAssets', 0)
    data.setdefault('isYouTube', False)
    data.setdefault('youTubePlayListURL', '')
    data.setdefault('youTubeURL', '')
    
    return data

def validate_section_assets_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and clean course section assets data"""
    required_fields = ['sectionFolder', 'courseId']
    
    for field in required_fields:
        if field not in data:
            raise ValueError(f"Missing required field: {field}")
    
    # Validate courseId
    if not validate_object_id(data['courseId']):
        raise ValueError("Invalid courseId")
    
    # Set defaults for optional fields
    data.setdefault('sectionDocs', [])
    data.setdefault('sectionPDF', [])
    data.setdefault('sectionAssets', [])
    
    # Validate sectionAssets structure
    for asset in data['sectionAssets']:
        if not isinstance(asset, dict) or 'filename' not in asset or 'filetype' not in asset:
            raise ValueError("Invalid section asset structure")
    
    return data
```

### .env

```
# Application Environment Variables
MONGO_URI=mongodb://localhost:27017
MONGO_DB=courseScanner
LOG_LEVEL=INFO

# JWT Configuration
JWT_SECRET_KEY=your-super-secret-jwt-key-change-in-production
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=30
JWT_REFRESH_EXPIRE_DAYS=7

# Google OAuth Configuration
GOOGLE_OAUTH_CLIENT_ID=88748525615-plpjtmg0bu9p129ts3nkf8jbhodlatdn.apps.googleusercontent.com
GOOGLE_OAUTH_CLIENT_SECRET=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
GOOGLE_OAUTH_REDIRECT_URI=http://localhost:8000/api/v1/auth/google/callback
#GOOGLE_OAUTH_REDIRECT_URI=http://courseportal.test.com:8000/api/v1/auth/google/callback
#GOOGLE_OAUTH_REDIRECT_URI=http://192.168.1.8:8000/api/v1/auth/google/callback
#GOOGLE_OAUTH_REDIRECT_URI=http://localhost:3000/auth/callback

GOOGLE_CLIENT_ID=88748525615-plpjtmg0bu9p129ts3nkf8jbhodlatdn.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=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

# Authentication Toggle
AUTH_ENABLED=false

# ========== NEW RBAC & SOCIAL AUTH CONFIGURATION ==========

# RBAC Configuration
RBAC_ENABLED=true
DEFAULT_USER_ROLE=student
ADMIN_EMAIL_DOMAINS=@admin.com,@yourcompany.com
INSTRUCTOR_EMAIL_DOMAINS=@instructor.com

# Social Auth Providers (Optional - for future expansion)
SOCIAL_AUTH_ENABLED=true
GITHUB_CLIENT_ID=your-github-client-id-optional
GITHUB_CLIENT_SECRET=your-github-client-secret-optional
MICROSOFT_CLIENT_ID=your-microsoft-client-id-optional
MICROSOFT_CLIENT_SECRET=your-microsoft-client-secret-optional

# Feature Flags
CONTINUE_WATCHING_ENABLED=true
BOOKMARKS_ENABLED=true
ADMIN_FEATURES_ENABLED=true


DEFAULT_USER_ROLE=student
ADMIN_EMAILS=admin@example.com,superuser@example.com


# ChatGPT
DEFAULT_ROLE_NAME=free_user
```

### docker-compose.yml

```
version: '3.8'

services:
  # FastAPI application service only
  app:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: course_video_api
    ports:
      - "8000:8000"  # Map host port 8000 to container port 8000
    volumes:
      - .:/app  # Mount current directory for hot-reload
      - ./logs.txt:/app/logs.txt  # Mount log file
    environment:
      - MONGO_URI=mongodb://host.docker.internal:27017
      - MONGO_DB=courseScanner
      - LOG_LEVEL=INFO
      - JWT_SECRET_KEY=your-super-secret-jwt-key-change-in-production
      - GOOGLE_OAUTH_CLIENT_ID=${GOOGLE_OAUTH_CLIENT_ID}
      - GOOGLE_OAUTH_CLIENT_SECRET=${GOOGLE_OAUTH_CLIENT_SECRET}
      - GOOGLE_OAUTH_REDIRECT_URI=http://localhost:8000/api/v1/auth/google/callback
      #- GOOGLE_OAUTH_REDIRECT_URI=http://192.168.1.8:8000/api/v1/auth/google/callback
      - AUTH_ENABLED=${AUTH_ENABLED:-true}  # Default to true if not set
    extra_hosts:
      - "host.docker.internal:host-gateway"  # Enable host machine access
    networks:
      - course_network

# Custom network for the application
networks:
  course_network:
    driver: bridge
```

### Dockerfile

```
# Use official Python runtime as base image
FROM python:3.9-slim

# Set working directory in container
WORKDIR /app

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# Install system dependencies required for Python packages
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first to leverage Docker cache
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose the port FastAPI runs on
EXPOSE 8000

# Command to run the application with hot-reload
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

### README.md

```
# Course Video Portal API

A FastAPI-based REST API for managing course videos, content, and section assets with MongoDB.

## Features

- CRUD operations for Courses, Course Contents, and Course Section Assets
- MongoDB integration with connection pooling
- CORS enabled
- Environment-based configuration
- Comprehensive logging
- Input validation with Pydantic models

## Setup

### Install dependencies
``` 
pip install -r requirements.txt 
```

### Update .env with your MongoDB connection details:
``` 
MONGO_URI=mongodb://localhost:27017
MONGO_DB=courseScanner
LOG_LEVEL=INFO
```

### Running the Server
``` 
python server.py
```

# API Documentation
* API URI: http://localhost:8000
* Swagger UI: http://localhost:8000/docs
* ReDoc: http://localhost:8000/redoc

# API Endpoints
## Courses
* GET /api/v1/courses - List all courses
* GET /api/v1/courses/{id} - Get course by ID
* POST /api/v1/courses - Create a new course
* PUT /api/v1/courses/{id} - Update a course
* DELETE /api/v1/courses/{id} - Delete a course
* GET /api/v1/courses/search/{query} - Search courses

## Course Contents
* GET /api/v1/course-contents - List all course contents
* GET /api/v1/course-contents/{id} - Get course content by ID
* GET /api/v1/courses/{course_id}/contents - Get contents by course
* POST /api/v1/course-contents - Create new course content
* PUT /api/v1/course-contents/{id} - Update course content
* DELETE /api/v1/course-contents/{id} - Delete course content

## Course Section Assets
* GET /api/v1/course-section-assets - List all section assets
* GET /api/v1/course-section-assets/{id} - Get section assets by ID
* GET /api/v1/courses/{course_id}/section-assets - Get section assets by course
* POST /api/v1/course-section-assets - Create new section assets
* PUT /api/v1/course-section-assets/{id} - Update section assets
* DELETE /api/v1/course-section-assets/{id} - Delete section assets

# Logging
Logs are written to logs.txt and printed to console. Log level can be configured via LOG_LEVEL environment variable.

# Docker setup for local development with hot-reload
## Dockerfile

* Python 3.9-slim: Lightweight base image
* PYTHONUNBUFFERED=1: Ensures Python output is sent straight to terminal
* Volume mount: /app directory is mounted for live code changes
* CMD with --reload: Enables FastAPI's hot-reload feature

## docker-compose.yml

* Volume mounting: ```.:/app``` syncs local code with container
* Service networking: Uses Docker's internal DNS (```mongodb``` hostname)
* Port mapping: Exposes both app (8000) and MongoDB (27017)
* Data persistence: Named volume mongodb_data preserves database



# Development workflow (With Docker):
* Make code changes locally
* Changes automatically reflect in running container (hot-reload)
* No need to rebuild or restart containers

## Start the application:
```
docker-compose up --build
```
## Key Benefits
* Hot-reload: Code changes instantly reflected without container rebuild
* Isolated environment: Consistent development setup across machines
* Service discovery: App automatically connects to MongoDB using service name
* Data persistence: Database survives container restarts
* Easy debugging: Access both app logs and database directly


# OpentID and Google Authentication
## Setup Instructions
* Create a Google OAuth App:
* Go to Google Cloud Console
* Create a new project or select existing one
* Enable Google+ API
* Create OAuth 2.0 credentials
* Save OAuth client secret JSON locally (Starting in June 2025, you will no longer be able to view or download the client secret once you close this dialog. Make sure you have copied or downloaded the information below and securely stored it.) 
* Add http://localhost:8000/api/v1/auth/google/callback to authorized redirect URIs
* Update ```.env``` file
* Update ```docker-compose.yml``` file

## Authentication Flow
1. Initiate Login: GET /api/v1/auth/google/login
2. Google OAuth: User authenticates with Google
3. Callback: Google redirects to /api/v1/auth/google/callback
4. Token Exchange: Backend exchanges code for user profile
5. JWT Issuance: Backend creates JWT token and returns to client
6. API Access: Client includes JWT in Authorization: Bearer <token> header

## Protected Endpoints Example
```
from auth.dependencies import get_current_active_user

@router.get("/protected-route")
async def protected_route(current_user: dict = Depends(get_current_active_user)):
    return {"message": "This is protected", "user": current_user}
```

# Authentication Feature Flag
## Enable/Disable Authentication in .env
```
AUTH_ENABLED=true
```

## Test the Feature
Check authentication status:
```
bash
curl http://localhost:8000/api/v1/auth/status
```
### 1. With AUTH_ENABLED=true:
* All routes require JWT tokens
* OAuth endpoints work normally
* Unauthorized requests get 401 errors

### 2. With AUTH_ENABLED=false:
* All routes are publicly accessible
* OAuth endpoints return "Authentication is disabled" message
* Dummy user is automatically provided to routes

## Key Features
✅ Environment-controlled: Toggle auth with AUTH_ENABLED environment variable

✅ Backward compatible: All existing code works without changes

✅ Smart dependencies: Routes automatically adapt to auth setting

✅ Informative: API docs and responses show current auth status

✅ Secure defaults: Authentication enabled by default

✅ No code changes: Just update .env file to toggle

## Usage Examples
### 1. Refresh Tokens (Form data)

```POST /api/v1/auth/refresh
Content-Type: application/x-www-form-urlencoded

refresh_token=your_refresh_token_here
```
### 2. Refresh Tokens (JSON body)
```
POST /api/v1/auth/refresh-json
Content-Type: application/json

{
  "refresh_token": "your_refresh_token_here"
}
```
### 3. Revoke All Tokens

```POST /api/v1/auth/revoke
Authorization: Bearer <access_token>
```
### 4. Get Token Information
```
GET /api/v1/auth/token-info
Authorization: Bearer <access_token>
```
### 5. OAuth Login (Now returns both tokens)
```
GET /api/v1/auth/google/login

# After OAuth flow, returns:
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": { ... }
}
```
## Sample Token Refresh Flow
### Step 1: Initial Authentication

```
* User logs in via OAuth
GET /api/v1/auth/google/login

# Response includes both tokens
{
  "access_token": "access_token_123",
  "refresh_token": "refresh_token_456", 
  "token_type": "bearer",
  "expires_in": 1800,
  "user": { ... }
}
```
### Step 2: Access Token Expires

```# API returns 401 when access token expires
GET /api/v1/courses
# Response: 401 Unauthorized
Step 3: Refresh Tokens
bash
# Use refresh token to get new tokens
POST /api/v1/auth/refresh
Content-Type: application/x-www-form-urlencoded

refresh_token=refresh_token_456

# Response with new tokens
{
  "access_token": "new_access_token_789",
  "refresh_token": "new_refresh_token_abc",
  "token_type": "bearer", 
  "expires_in": 1800,
  "user": { ... }
}
```

### Step 4: Continue with New Tokens

```# Use new access token for API calls
GET /api/v1/courses
Authorization: Bearer new_access_token_789

```

### Key Features
✅ Token Refresh Endpoint: /auth/refresh and /auth/refresh-json

✅ Dual Token System: Access tokens (short-lived) + Refresh tokens (long-lived)

✅ Secure Token Verification: Separate verification for access vs refresh tokens

✅ Token Revocation: Ability to revoke all tokens for a user

✅ Token Information: Endpoint to inspect token details

✅ Flexible Input: Support for both form data and JSON requests

✅ Proper Error Handling: Clear error messages for various failure scenarios

✅ Security Best Practices: Refresh tokens are long-lived but can be revoked

✅ Backward Compatible: Existing OAuth flow now returns both tokens


# ETag functionality for atomic updates with proper HTTP status codes.

## [ETag functionality for atomic updates README](README_ETag.md)

## HTTP Status Codes Implementation
The ETag implementation uses these HTTP status codes:

* 200 OK: Successful GET, PUT, PATCH without ETag
* 201 Created: Successful POST with Location header
* 304 Not Modified: Can be implemented for conditional GET with If-None-Match
* 412 Precondition Failed: ETag mismatch in If-Match header
* 404 Not Found: Resource not found
* 400 Bad Request: Invalid data

## Key Features Implemented
✅ Complete ETag support for all three resources (courses, course_contents, course_section_assets)

✅ Atomic updates with If-Match header verification

✅ Conditional GET with If-None-Match header (304 Not Modified)

✅ HEAD requests for metadata retrieval

✅ Proper HTTP status codes for all scenarios

✅ Consistent API pattern across all resources

✅ Cache control headers for proper client caching

✅ ETag Generation: MD5 hash of content + timestamp

✅ Conditional Operations: PUT, PATCH, DELETE with ETag

✅ Proper HTTP Status Codes: 412 for precondition failures


## Usage Examples
### 1. Get resource with ETag
```
GET /api/v1/course-contents/690e3aeba665142da640b72c123

# Response includes: ETag: "abc123"
 cache-control: must-revalidate 
 content-length: 9115 
 content-type: application/json 
 date: Sun,09 Nov 2025 17:20:13 GMT 
 etag: "c396530a17019954a51cf860dfc73adc" 
 server: uvicorn 
 
```


### 2. Atomic update with ETag
```
'PUT' \
  'http://localhost:8000/api/v1/course-contents/690e3aeba665142da640b72c' \
  -H 'accept: application/json' \
  -H 'If-Match: c396530a17019954a51cf860dfc73adc' \
  -H 'Content-Type: application/json' \
  -d '{
  "lessonImg":"img URL11"
}'

# Response Header includes: ETag: "8b245dd2b75beca344e0e9c412a4787f"
    access-control-allow-credentials: true 
    content-length: 9116 
    content-type: application/json 
    date: Sun,09 Nov 2025 17:21:38 GMT 
    etag: "8b245dd2b75beca344e0e9c412a4787f" 
    server: uvicorn 


# Response with invalid ETag: "8b245dd2b75beca344e0e9c42a4787f"
# Response Body 
{
  "detail": "Precondition Failed - Resource has been modified"
}
Response Header
    access-control-allow-credentials: true 
    content-length: 61 
    content-type: application/json 
    date: Sun,09 Nov 2025 17:37:06 GMT 
    server: uvicorn 
```

### 3. Conditional delete with ETag
```
    DELETE /api/v1/course-contents/690e3aeba665142da640b72c123
    If-Match: "8b245dd2b75beca344e0e9c42a4787f"
```


### 4. HEAD request to get ETag
```
    HEAD /api/v1/courses/8b245dd2b75beca344e0e9c42a4787f

    # Response includes ETag header
        cache-control: must-revalidate 
        content-length: 0 
        date: Sun,09 Nov 2025 17:42:04 GMT 
        etag: "48724e956394b9b1029d7179663a2183" 
        server: uvicorn 
```


# Content Search functionality
## Usage Examples
### 1. Field Presets
```
    # Minimal fields
    GET /api/v1/course-contents?preset=minimal


    # Transcript-focused fields
    GET /api/v1/course-contents?preset=transcript

    # Search results (optimized for search)
    GET /api/v1/course-contents/search/transcript?keywords=python&preset=search_results
```

### 2. Custom Field Selection

```
    # Include specific fields
    GET /api/v1/course-contents?fields=title,section,videoFilename

    # Exclude specific fields
    GET /api/v1/course-contents?fields=-lessonTranscript,-lessonDescription

    # Mixed include/exclude
    GET /api/v1/course-contents?fields=title,section,-_id,-createdAt

```

### 3. Search with Field Limiting

```
    # Search with minimal fields

    GET /api/v1/course-contents/search/transcript?keywords=machine,learning&fields=title,section,courseTitle

    # Multi-field search with custom return fields
    GET /api/v1/course-contents/search/multi-field?query=python&return_fields=title,section,lessonTranscript

```
### 4. Advanced Search with Field Control

```
    POST /api/v1/course-contents/search/advanced?fields=title,section,courseTitle,fileSizeBytes
    Content-Type: application/json

    {
    "transcript_keywords": ["machine", "learning"],
    "min_file_size": 1000000
    }

```

### 5. Get Available Presets

```
GET /api/v1/course-contents/fields/presets

```

### Available Field Presets
* minimal: ["_id", "title", "section", "courseId"]

* basic: ["_id", "title", "section", "courseTitle", "videoFilename", "fileSizeBytes"]

* transcript: ["_id", "title", "section", "lessonTranscript", "courseTitle"]

* list: ["_id", "title", "section", "courseTitle", "lessonCount", "videoFilename"]

* search_results: ["_id", "title", "section", "courseTitle", "lessonTranscript", "videoFilename"]

* full: All fields (default)

### Key Features
✅ Field Presets: Predefined field sets for common use cases

✅ Custom Field Selection: Include/exclude specific fields

✅ Field Exclusion: Use -field_name to exclude fields

✅ Database-Level Optimization: MongoDB projection for efficient queries

✅ Nested Field Support: Support for nested field selection

✅ Backward Compatible: Default behavior returns all fields

✅ Performance: Reduced data transfer and processing

✅ Flexible API: Works with all search endpoints

# Comprehensive Health Check

## Updated requirements.txt

```
fastapi==0.104.1
uvicorn==0.24.0
pymongo==4.5.0
python-dotenv==1.0.0
python-multipart==0.0.6
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
authlib==1.3.0
httpx==0.27.0
python-social-auth==0.3.6
PyJWT==2.8.0
psutil==5.9.6
gpustat==1.1.0
netifaces==0.11.0
```

## Usage Examples
### 1. Comprehensive Health Check

```GET /health```

Returns complete system information including:

* CPU usage, cores, frequency, load average
* Memory usage (virtual and swap)
* Disk usage and I/O statistics
* Network interfaces and traffic
* GPU information (if available)
* Process-specific metrics
* Docker container info
* Database connection status

### 2. Basic Health Check
```
GET /health/basic
Returns minimal health information.
```
### 3. System Information Only
```
GET /health/system
Returns only system hardware information.
```
4. Database Health Only
```
GET /health/database
Returns only database connection and statistics.
```

# Continue Watching API - Complete Guide

A comprehensive Continue Watching functionality similar to Netflix/YouTube with cross-devi

* ## [Continue Watching API README](README_Continue_Watching.md)

# Admin Functionality

* ## [Admin Functionality README](README_Admin_Features.md)

```

### requirements.txt

```
fastapi==0.104.1
uvicorn==0.24.0
pymongo==4.5.0
python-dotenv==1.0.0
python-multipart==0.0.6
#python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
authlib==1.3.0
httpx==0.27.0
#python-social-auth==0.3.6
PyJWT==2.8.0
psutil==5.9.6
gpustat==1.1.0
netifaces==0.11.0

# ====
# fastapi==0.104.1
# uvicorn==0.24.0
# pymongo==4.5.0
# python-dotenv==1.0.0
# python-multipart==0.0.6
# PyJWT==2.8.0
# passlib[bcrypt]==1.7.4
# authlib==1.3.0
# httpx==0.27.0
# psutil==5.9.6
# gpustat==1.1.0
# netifaces==0.11.0

```

### server.py

```
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
import time
from dotenv import load_dotenv

from db.conn import get_database, close_connection

# Load environment variables
load_dotenv()

# Configure logging - Filter out watchfiles logs
class WatchFilesFilter(logging.Filter):
    def filter(self, record):
        # Filter out watchfiles logs
        if 'watchfiles' in record.name.lower():
            return False
        # Filter out the specific "1 change detected" message
        if 'change detected' in record.getMessage().lower():
            return False
        return True

# Configure logging
logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO'),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs.txt', mode='a'),
        logging.StreamHandler()
    ]
)

# Apply filter to root logger
logging.getLogger().addFilter(WatchFilesFilter())

# Also apply to uvicorn and watchfiles loggers specifically
for logger_name in ['watchfiles', 'uvicorn.error', 'uvicorn.access']:
    logging.getLogger(logger_name).setLevel(logging.WARNING)
    logging.getLogger(logger_name).addFilter(WatchFilesFilter())

logger = logging.getLogger(__name__)

# Rest of your server.py code remains the same...
app = FastAPI(
    title="Course Video Portal API",
    description="A FastAPI backend for course video portal with MongoDB and Social Auth" + 
                (" (Authentication: ENABLED)" if os.getenv("AUTH_ENABLED", "true").lower() == "true" else " (Authentication: DISABLED)"),
    version="1.0.0",
)

# CORS middleware - update for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://192.168.1.8:3000"],  # Frontend URLs
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    """Initialize database connection on startup with retry logic"""
    logger.info("Starting Course Video API Server")
    
    # Log authentication status
    if os.getenv("AUTH_ENABLED", "true").lower() == "true":
        logger.info("🔐 Authentication is ENABLED")
    else:
        logger.warning("🔓 Authentication is DISABLED - all routes are publicly accessible")
    
    max_retries = 5
    retry_delay = 3  # seconds
    
    for attempt in range(max_retries):
        try:
            # Test database connection (synchronous)
            db = get_database()
            db.command('ping')
            logger.info("Successfully connected to MongoDB")
            
            # Ensure users collection exists and has indexes
            users_collection = db["users"]
            users_collection.create_index([("provider", 1), ("provider_id", 1)], unique=True)
            users_collection.create_index([("email", 1)])
            logger.info("Database indexes ensured")
            break
        except Exception as e:
            if attempt < max_retries - 1:
                logger.warning(f"Failed to connect to MongoDB (attempt {attempt + 1}/{max_retries}): {e}")
                logger.info(f"Retrying in {retry_delay} seconds...")
                time.sleep(retry_delay)
            else:
                logger.error(f"Failed to connect to MongoDB after {max_retries} attempts: {e}")
                logger.info("Application starting without database connection")

@app.on_event("shutdown")
async def shutdown_event():
    """Close database connection on shutdown"""
    logger.info("Shutting down Course Video API Server")
    close_connection()

# Include routers
from routers import courses, course_contents, course_section_assets, health
from routers.admin import router as admin_router
from routers.auth import router as auth_router
from routers.section_bookmarks import router as section_bookmarks_router
from routers.continue_watching import router as continue_watching_router

app.include_router(courses.router, prefix="/api/v1", tags=["courses"])
app.include_router(course_contents.router, prefix="/api/v1", tags=["course-contents"])
app.include_router(course_section_assets.router, prefix="/api/v1", tags=["course-section-assets"])
app.include_router(auth_router, prefix="/api/v1", tags=["authentication"])
app.include_router(section_bookmarks_router, prefix="/api/v1", tags=["section-bookmarks"])
app.include_router(health.router, prefix="/api/v1", tags=["health"])
app.include_router(continue_watching_router, prefix="/api/v1", tags=["continue-watching"])
app.include_router(admin_router, prefix="/api/v1", tags=["admin"])


@app.get("/")
async def root():
    auth_status = "enabled" if os.getenv("AUTH_ENABLED", "true").lower() == "true" else "disabled"
    return {
        "message": "Course Video Portal API", 
        "status": "running",
        "authentication": auth_status,
        "timestamp": time.time()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level=os.getenv('LOG_LEVEL', 'info').lower()
    )
```