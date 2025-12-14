from typing import List, Dict, Any
from datetime import datetime
from bson import ObjectId

class APIAuditModel:
    @staticmethod
    def create_audit_event(data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new API audit event document"""
        now = datetime.utcnow()
        
        audit_event = {
            "api_key_id": ObjectId(data["api_key_id"]),
            "user_id": ObjectId(data["user_id"]),
            "action": data["action"],
            "endpoint": data.get("endpoint", ""),
            "method": data.get("method", ""),
            "ip_address": data.get("ip_address", ""),
            "user_agent": data.get("user_agent", ""),
            "request_data": data.get("request_data", {}),
            "response_status": data.get("response_status"),
            "response_time_ms": data.get("response_time_ms", 0),
            "error_message": data.get("error_message", ""),
            "timestamp": now,
            "metadata": data.get("metadata", {})
        }
        
        return audit_event
    
    @staticmethod
    def serialize_audit_event(audit_doc: Dict[str, Any]) -> Dict[str, Any]:
        """Serialize audit event document for API response"""
        if not audit_doc:
            return None
        
        serialized = audit_doc.copy()
        
        # Convert ObjectId to string
        for id_field in ["_id", "api_key_id", "user_id"]:
            if id_field in serialized and isinstance(serialized[id_field], ObjectId):
                serialized[id_field] = str(serialized[id_field])
        
        # Convert datetime to ISO format strings
        if "timestamp" in serialized and isinstance(serialized["timestamp"], datetime):
            serialized["timestamp"] = serialized["timestamp"].isoformat()
        
        return serialized
    
    @staticmethod
    def serialize_audit_event_list(events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Serialize list of audit event documents"""
        return [APIAuditModel.serialize_audit_event(event) for event in events if event]