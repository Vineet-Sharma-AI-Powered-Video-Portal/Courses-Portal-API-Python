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