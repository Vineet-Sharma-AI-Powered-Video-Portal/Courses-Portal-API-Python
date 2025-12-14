from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime, timedelta

from models.api_key import APIKeyModel
from utils.validation import validate_object_id
from utils.etag import generate_etag, verify_etag

logger = logging.getLogger(__name__)

class APIKeyService:
    def __init__(self, collection):
        self.collection = collection
    
    def create_api_key(self, api_key_data: Dict[str, Any], created_by: str) -> Dict[str, Any]:
        """Create a new API key"""
        try:
            # Validate required fields
            if "user_id" not in api_key_data:
                raise ValueError("user_id is required")
            
            if not validate_object_id(api_key_data["user_id"]):
                raise ValueError("Invalid user_id format")
            
            if not validate_object_id(created_by):
                raise ValueError("Invalid created_by user_id format")
            
            # Create API key document
            api_key_doc, raw_api_key = APIKeyModel.create_api_key(api_key_data, created_by)
            
            # Insert into database
            result = self.collection.insert_one(api_key_doc)
            
            # Retrieve created API key (without hash)
            created_api_key = self.collection.find_one({"_id": result.inserted_id})
            serialized = APIKeyModel.serialize_api_key(created_api_key)
            
            # Add raw API key to response (only shown once)
            serialized["api_key"] = raw_api_key
            serialized["api_key_full"] = f"kplabs_{raw_api_key}"
            
            logger.info(f"Created API key for user {api_key_data['user_id']}")
            return serialized
            
        except Exception as e:
            logger.error(f"Error creating API key: {e}")
            raise
    
    def get_api_key_by_hash(self, api_key_hash: str) -> Optional[Dict[str, Any]]:
        """Get API key by its hash"""
        try:
            api_key = self.collection.find_one({
                "key_hash": api_key_hash,
                "is_active": True
            })
            
            if not api_key:
                return None
            
            return APIKeyModel.serialize_api_key(api_key, include_hash=False)
        except Exception as e:
            logger.error(f"Error retrieving API key by hash: {e}")
            raise
    
    def get_api_key_by_prefix(self, key_prefix: str) -> Optional[Dict[str, Any]]:
        """Get API key by prefix (for lookup)"""
        try:
            api_key = self.collection.find_one({
                "key_prefix": key_prefix,
                "is_active": True
            })
            
            return APIKeyModel.serialize_api_key(api_key, include_hash=True)
        except Exception as e:
            logger.error(f"Error retrieving API key by prefix: {e}")
            raise
    
    def get_user_api_keys(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all API keys for a user"""
        try:
            if not validate_object_id(user_id):
                return []
            
            cursor = self.collection.find({
                "user_id": ObjectId(user_id)
            }).sort("created_at", -1)
            
            api_keys = list(cursor)
            return APIKeyModel.serialize_api_key_list(api_keys)
        except Exception as e:
            logger.error(f"Error retrieving API keys for user {user_id}: {e}")
            raise
    
    def get_all_api_keys(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """Get all API keys (admin only)"""
        try:
            cursor = self.collection.find().skip(skip).limit(limit).sort("created_at", -1)
            api_keys = list(cursor)
            return APIKeyModel.serialize_api_key_list(api_keys)
        except Exception as e:
            logger.error(f"Error retrieving all API keys: {e}")
            raise
    
    def update_api_key(self, api_key_id: str, update_data: Dict[str, Any], updated_by: str) -> Optional[Dict[str, Any]]:
        """Update an API key"""
        try:
            if not validate_object_id(api_key_id) or not validate_object_id(updated_by):
                return None
            
            # Create update document
            update_doc = APIKeyModel.update_api_key(update_data, updated_by)
            
            if not update_doc:
                return None
            
            # Update in database
            result = self.collection.update_one(
                {"_id": ObjectId(api_key_id)},
                {"$set": update_doc}
            )
            
            if result.modified_count == 0:
                return None
            
            # Retrieve updated API key
            updated_api_key = self.collection.find_one({"_id": ObjectId(api_key_id)})
            logger.info(f"Updated API key: {api_key_id}")
            
            return APIKeyModel.serialize_api_key(updated_api_key)
        except Exception as e:
            logger.error(f"Error updating API key {api_key_id}: {e}")
            raise
    
    def revoke_api_key(self, api_key_id: str, revoked_by: str) -> bool:
        """Revoke/disable an API key"""
        try:
            if not validate_object_id(api_key_id) or not validate_object_id(revoked_by):
                return False
            
            result = self.collection.update_one(
                {"_id": ObjectId(api_key_id)},
                {
                    "$set": {
                        "is_active": False,
                        "updated_at": datetime.utcnow(),
                        "updated_by": ObjectId(revoked_by)
                    }
                }
            )
            
            success = result.modified_count > 0
            if success:
                logger.info(f"Revoked API key: {api_key_id}")
            
            return success
        except Exception as e:
            logger.error(f"Error revoking API key {api_key_id}: {e}")
            raise
    
    def delete_api_key(self, api_key_id: str) -> bool:
        """Permanently delete an API key"""
        try:
            if not validate_object_id(api_key_id):
                return False
            
            result = self.collection.delete_one({"_id": ObjectId(api_key_id)})
            
            success = result.deleted_count > 0
            if success:
                logger.info(f"Deleted API key: {api_key_id}")
            
            return success
        except Exception as e:
            logger.error(f"Error deleting API key {api_key_id}: {e}")
            raise
    
    def increment_usage(self, api_key_id: str) -> bool:
        """Increment usage count and update last used timestamp"""
        try:
            if not validate_object_id(api_key_id):
                return False
            
            result = self.collection.update_one(
                {"_id": ObjectId(api_key_id)},
                {
                    "$inc": {"usage_count": 1},
                    "$set": {"last_used_at": datetime.utcnow()}
                }
            )
            
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error incrementing usage for API key {api_key_id}: {e}")
            raise
    
    def validate_api_key(self, api_key: str) -> Optional[Dict[str, Any]]:
        """Validate API key and return key info if valid"""
        try:
            # Check if API key has the expected format
            if not api_key or len(api_key) < 10:
                return None
            
            # Strip prefix if present
            if api_key.startswith("kplabs_"):
                api_key = api_key[7:]  # Remove "kplabs_" prefix
            
            # Extract prefix for lookup
            key_prefix = api_key[:8]
            
            # Get API key by prefix
            api_key_doc = self.get_api_key_by_prefix(key_prefix)
            if not api_key_doc or not api_key_doc.get("key_hash"):
                return None
            
            # Verify API key
            is_valid = APIKeyModel.verify_api_key(api_key, api_key_doc["key_hash"])
            if not is_valid:
                return None
            
            # Check if key is active and not expired
            if not api_key_doc.get("is_active", True):
                return None
            
            if api_key_doc.get("expires_at"):
                expires_at = datetime.fromisoformat(api_key_doc["expires_at"].replace('Z', '+00:00'))
                if expires_at < datetime.utcnow():
                    return None
            
            # Remove sensitive data before returning
            api_key_doc.pop("key_hash", None)
            
            return api_key_doc
        except Exception as e:
            logger.error(f"Error validating API key: {e}")
            return None
    
    def get_api_key_stats(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Get API key statistics"""
        try:
            query = {}
            if user_id and validate_object_id(user_id):
                query["user_id"] = ObjectId(user_id)
            
            # Get total count
            total_count = self.collection.count_documents(query)
            
            # Get active count
            active_query = {**query, "is_active": True}
            active_count = self.collection.count_documents(active_query)
            
            # Get expired count
            expired_query = {
                **query,
                "expires_at": {"$lt": datetime.utcnow()},
                "is_active": True
            }
            expired_count = self.collection.count_documents(expired_query)
            
            # Get recent usage
            week_ago = datetime.utcnow() - timedelta(days=7)
            recent_usage = self.collection.count_documents({
                **query,
                "last_used_at": {"$gte": week_ago}
            })
            
            # Get top used keys
            top_keys = list(self.collection.find(
                query,
                {"name": 1, "usage_count": 1, "last_used_at": 1}
            ).sort("usage_count", -1).limit(5))
            
            return {
                "total_keys": total_count,
                "active_keys": active_count,
                "expired_keys": expired_count,
                "recently_used_keys": recent_usage,
                "top_keys": APIKeyModel.serialize_api_key_list(top_keys)
            }
        except Exception as e:
            logger.error(f"Error getting API key stats: {e}")
            raise