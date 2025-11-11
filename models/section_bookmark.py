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