from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from bson import ObjectId
import secrets
import hashlib

class APIKeyModel:
    @staticmethod
    def create_api_key(data: Dict[str, Any], created_by: str) -> Dict[str, Any]:
        """Create a new API key document"""
        now = datetime.utcnow()
        
        # Generate API key and hash
        raw_api_key = APIKeyModel.generate_api_key()
        key_prefix = raw_api_key[:8]
        key_hash = APIKeyModel.hash_api_key(raw_api_key)
        
        # Calculate expiry
        expires_at = None
        if data.get("validity_days"):
            expires_at = now + timedelta(days=data["validity_days"])
        
        api_key_doc = {
            "name": data.get("name", ""),
            "user_id": ObjectId(data["user_id"]),
            "key_prefix": key_prefix,
            "key_hash": key_hash,
            "description": data.get("description", ""),
            "permissions": data.get("permissions", []),
            "rate_limit": data.get("rate_limit", 1000),  # requests per minute
            "is_active": data.get("is_active", True),
            "created_at": now,
            "updated_at": now,
            "last_used_at": None,
            "expires_at": expires_at,
            "created_by": ObjectId(created_by),
            "updated_by": ObjectId(created_by),
            "usage_count": 0
        }
        
        return api_key_doc, raw_api_key
    
    @staticmethod
    def generate_api_key() -> str:
        """Generate a secure API key"""
        # Generate 64-character hex string
        return secrets.token_hex(32)
    
    @staticmethod
    def hash_api_key(api_key: str) -> str:
        """Hash API key for secure storage"""
        return hashlib.sha256(api_key.encode()).hexdigest()
    
    @staticmethod
    def verify_api_key(api_key: str, stored_hash: str) -> bool:
        """Verify API key against stored hash"""
        return APIKeyModel.hash_api_key(api_key) == stored_hash
    
    @staticmethod
    def update_api_key(data: Dict[str, Any], updated_by: str) -> Dict[str, Any]:
        """Create update document for API key"""
        update_data = {}
        
        update_fields = [
            "name", "description", "permissions", "rate_limit", 
            "is_active", "expires_at"
        ]
        
        for field in update_fields:
            if field in data:
                update_data[field] = data[field]
        
        # Always update these fields
        update_data["updated_at"] = datetime.utcnow()
        update_data["updated_by"] = ObjectId(updated_by)
        
        return update_data
    
    @staticmethod
    def serialize_api_key(api_key_doc: Dict[str, Any], include_hash: bool = False) -> Dict[str, Any]:
        """Serialize API key document for API response"""
        if not api_key_doc:
            return None
        
        serialized = api_key_doc.copy()
        
        # Convert ObjectId to string
        id_fields = ["_id", "user_id", "created_by", "updated_by"]
        for field in id_fields:
            if field in serialized and isinstance(serialized[field], ObjectId):
                serialized[field] = str(serialized[field])
        
        # Convert datetime to ISO format strings
        for date_field in ["created_at", "updated_at", "last_used_at", "expires_at"]:
            if date_field in serialized and isinstance(serialized[date_field], datetime):
                serialized[date_field] = serialized[date_field].isoformat()
        
        # Remove sensitive fields unless explicitly requested
        if not include_hash:
            serialized.pop("key_hash", None)
        
        # Add metadata
        serialized["is_expired"] = False
        if serialized.get("expires_at"):
            expires_at = datetime.fromisoformat(serialized["expires_at"].replace('Z', '+00:00'))
            serialized["is_expired"] = expires_at < datetime.utcnow()
        
        serialized["is_valid"] = serialized.get("is_active", True) and not serialized["is_expired"]
        
        return serialized
    
    @staticmethod
    def serialize_api_key_list(api_keys: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Serialize list of API key documents"""
        return [APIKeyModel.serialize_api_key(key) for key in api_keys if key]