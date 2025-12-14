from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime, timedelta

from models.api_audit import APIAuditModel
from utils.validation import validate_object_id

logger = logging.getLogger(__name__)

class APIAuditService:
    def __init__(self, collection):
        self.collection = collection
    
    def log_api_event(self, audit_data: Dict[str, Any]) -> str:
        """Log an API audit event"""
        try:
            # Validate required fields
            if "api_key_id" not in audit_data or "user_id" not in audit_data or "action" not in audit_data:
                raise ValueError("Missing required audit fields")
            
            # Create audit event document
            audit_doc = APIAuditModel.create_audit_event(audit_data)
            
            # Insert into database
            result = self.collection.insert_one(audit_doc)
            
            logger.debug(f"Logged API audit event: {audit_data['action']}")
            return str(result.inserted_id)
            
        except Exception as e:
            logger.error(f"Failed to log API audit event: {e}")
            return None
    
    def get_api_key_events(self, api_key_id: str, limit: int = 100, skip: int = 0) -> List[Dict[str, Any]]:
        """Get audit events for a specific API key"""
        try:
            if not validate_object_id(api_key_id):
                return []
            
            cursor = self.collection.find({
                "api_key_id": ObjectId(api_key_id)
            }).sort("timestamp", -1).skip(skip).limit(limit)
            
            events = list(cursor)
            return APIAuditModel.serialize_audit_event_list(events)
        except Exception as e:
            logger.error(f"Error retrieving API key events: {e}")
            raise
    
    def get_user_api_events(self, user_id: str, limit: int = 100, skip: int = 0) -> List[Dict[str, Any]]:
        """Get audit events for a specific user's API keys"""
        try:
            if not validate_object_id(user_id):
                return []
            
            cursor = self.collection.find({
                "user_id": ObjectId(user_id)
            }).sort("timestamp", -1).skip(skip).limit(limit)
            
            events = list(cursor)
            return APIAuditModel.serialize_audit_event_list(events)
        except Exception as e:
            logger.error(f"Error retrieving user API events: {e}")
            raise
    
    def get_recent_api_events(self, hours: int = 24, limit: int = 1000) -> List[Dict[str, Any]]:
        """Get recent API audit events"""
        try:
            since = datetime.utcnow() - timedelta(hours=hours)
            
            cursor = self.collection.find({
                "timestamp": {"$gte": since}
            }).sort("timestamp", -1).limit(limit)
            
            events = list(cursor)
            return APIAuditModel.serialize_audit_event_list(events)
        except Exception as e:
            logger.error(f"Error retrieving recent API events: {e}")
            raise
    
    def get_api_usage_stats(self, api_key_id: Optional[str] = None, 
                          user_id: Optional[str] = None, 
                          days: int = 30) -> Dict[str, Any]:
        """Get API usage statistics"""
        try:
            query = {}
            
            if api_key_id and validate_object_id(api_key_id):
                query["api_key_id"] = ObjectId(api_key_id)
            
            if user_id and validate_object_id(user_id):
                query["user_id"] = ObjectId(user_id)
            
            since = datetime.utcnow() - timedelta(days=days)
            query["timestamp"] = {"$gte": since}
            
            # Get total requests
            total_requests = self.collection.count_documents(query)
            
            # Get requests by endpoint
            endpoint_stats = list(self.collection.aggregate([
                {"$match": query},
                {"$group": {
                    "_id": "$endpoint",
                    "count": {"$sum": 1},
                    "avg_response_time": {"$avg": "$response_time_ms"},
                    "error_count": {
                        "$sum": {
                            "$cond": [{"$ne": ["$error_message", ""]}, 1, 0]
                        }
                    }
                }},
                {"$sort": {"count": -1}},
                {"$limit": 10}
            ]))
            
            # Get requests by status
            status_stats = list(self.collection.aggregate([
                {"$match": query},
                {"$group": {
                    "_id": "$response_status",
                    "count": {"$sum": 1}
                }},
                {"$sort": {"count": -1}}
            ]))
            
            # Get hourly distribution for last 24 hours
            day_ago = datetime.utcnow() - timedelta(hours=24)
            hourly_stats = list(self.collection.aggregate([
                {"$match": {**query, "timestamp": {"$gte": day_ago}}},
                {"$group": {
                    "_id": {
                        "hour": {"$hour": "$timestamp"},
                        "date": {
                            "$dateToString": {
                                "format": "%Y-%m-%d",
                                "date": "$timestamp"
                            }
                        }
                    },
                    "count": {"$sum": 1}
                }},
                {"$sort": {"_id.date": 1, "_id.hour": 1}}
            ]))
            
            return {
                "total_requests": total_requests,
                "time_period_days": days,
                "endpoints": endpoint_stats,
                "status_codes": status_stats,
                "hourly_distribution": hourly_stats
            }
        except Exception as e:
            logger.error(f"Error getting API usage stats: {e}")
            raise
    
    def cleanup_old_audit_logs(self, days_old: int = 90) -> int:
        """Clean up old audit logs"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_old)
            
            result = self.collection.delete_many({
                "timestamp": {"$lt": cutoff_date}
            })
            
            deleted_count = result.deleted_count
            if deleted_count > 0:
                logger.info(f"Cleaned up {deleted_count} old API audit logs")
            
            return deleted_count
        except Exception as e:
            logger.error(f"Error cleaning up old audit logs: {e}")
            raise