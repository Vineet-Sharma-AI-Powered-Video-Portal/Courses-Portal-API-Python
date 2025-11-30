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
    def create_local_user(email: str, username: str, password_hash: str, name: str = "") -> Dict[str, Any]:
        """Create a new local user document"""
        now = datetime.utcnow()
        
        user = {
            "provider": "local",
            "provider_id": "",  # Not applicable for local users
            "email": email,
            "username": username,  # Add username field
            "name": name or username,
            "password_hash": password_hash,  # Store hashed password
            "is_active": True,
            "last_login": now,
            "created_at": now,
            "updated_at": now,
            "email_verified": False,  # Track email verification status
        }

        user["roles"] = normalize_roles([], ensure_default=True)  # Default role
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
        serialized.pop("password_hash", None)  # Never return password hash
        
        return serialized

class TokenData:
    def __init__(self, user_id: str, email: str, is_admin: bool = False, roles: Optional[List[str]] = None):
        self.user_id = user_id
        self.email = email
        self.is_admin = is_admin
        self.roles = roles or []