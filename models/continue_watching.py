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
            "courseFolder": data.get("courseFolder", ""),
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