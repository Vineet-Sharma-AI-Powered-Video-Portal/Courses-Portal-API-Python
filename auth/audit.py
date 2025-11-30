import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from bson import ObjectId

from db.conn import get_database

logger = logging.getLogger(__name__)

class AuditEventTypes:
    """Audit event type constants"""
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILED = "login_failed"
    LOGOUT = "logout"
    REGISTER = "register"
    PASSWORD_CHANGE = "password_change"
    PASSWORD_RESET_REQUEST = "password_reset_request"
    PASSWORD_RESET_COMPLETE = "password_reset_complete"
    PROFILE_UPDATE = "profile_update"
    ROLE_CHANGE = "role_change"
    ACCOUNT_LOCKED = "account_locked"
    ACCOUNT_UNLOCKED = "account_unlocked"
    TOKEN_REFRESH = "token_refresh"
    TOKEN_REVOKED = "token_revoked"
    SOCIAL_TO_LOCAL_CONVERSION = "social_to_local_conversion"
    PASSWORD_ADDED_TO_SOCIAL = "password_added_to_social"

class AuditService:
    def __init__(self):
        self.db = get_database()
        self.audit_collection = self.db["audit_logs"]
    
    def log_event(
        self,
        event_type: str,
        user_id: Optional[str] = None,
        email: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        success: bool = True,
        resource: Optional[str] = None
    ) -> str:
        """Log an audit event"""
        try:
            audit_event = {
                "event_type": event_type,
                "timestamp": datetime.utcnow(),
                "user_id": ObjectId(user_id) if user_id and ObjectId.is_valid(user_id) else None,
                "email": email,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "details": details or {},
                "success": success,
                "resource": resource
            }
            
            result = self.audit_collection.insert_one(audit_event)
            logger.info(f"Audit event logged: {event_type} for user {email or user_id}")
            return str(result.inserted_id)
            
        except Exception as e:
            logger.error(f"Failed to log audit event: {e}")
            return None
    
    def get_user_events(
        self,
        user_id: str,
        event_types: Optional[List[str]] = None,
        limit: int = 100,
        skip: int = 0
    ) -> List[Dict[str, Any]]:
        """Get audit events for a specific user"""
        try:
            query = {"user_id": ObjectId(user_id)}
            if event_types:
                query["event_type"] = {"$in": event_types}
            
            cursor = self.audit_collection.find(query).sort("timestamp", -1).skip(skip).limit(limit)
            
            events = []
            for event in cursor:
                event["_id"] = str(event["_id"])
                event["user_id"] = str(event["user_id"]) if event.get("user_id") else None
                events.append(event)
            
            return events
            
        except Exception as e:
            logger.error(f"Failed to get user audit events: {e}")
            return []
    
    def get_recent_events(
        self,
        hours: int = 24,
        event_types: Optional[List[str]] = None,
        limit: int = 1000
    ) -> List[Dict[str, Any]]:
        """Get recent audit events across all users"""
        try:
            since = datetime.utcnow() - timedelta(hours=hours)
            query = {"timestamp": {"$gte": since}}
            
            if event_types:
                query["event_type"] = {"$in": event_types}
            
            cursor = self.audit_collection.find(query).sort("timestamp", -1).limit(limit)
            
            events = []
            for event in cursor:
                event["_id"] = str(event["_id"])
                event["user_id"] = str(event["user_id"]) if event.get("user_id") else None
                events.append(event)
            
            return events
            
        except Exception as e:
            logger.error(f"Failed to get recent audit events: {e}")
            return []
    
    def get_failed_login_attempts(
        self,
        email: str,
        hours: int = 1
    ) -> int:
        """Count failed login attempts for an email in the last N hours"""
        try:
            since = datetime.utcnow() - timedelta(hours=hours)
            
            count = self.audit_collection.count_documents({
                "email": email,
                "event_type": AuditEventTypes.LOGIN_FAILED,
                "timestamp": {"$gte": since}
            })
            
            return count
            
        except Exception as e:
            logger.error(f"Failed to count failed login attempts: {e}")
            return 0

# Global audit service instance
audit_service = AuditService()