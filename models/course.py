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