from typing import List, Dict, Any
from datetime import datetime
from bson import ObjectId

class CourseSectionAssetsModel:
    @staticmethod
    def create_assets(data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new course section assets document with proper structure"""
        now = datetime.utcnow()
        
        assets = {
            "sectionFolder": data["sectionFolder"],
            "sectionDocs": data.get("sectionDocs", []),
            "sectionPDF": data.get("sectionPDF", []),
            "sectionAssets": data.get("sectionAssets", []),
            "courseId": ObjectId(data["courseId"]),
            "createdAt": now,
            "updatedAt": now
        }
        
        return assets
    
    @staticmethod
    def update_assets(data: Dict[str, Any]) -> Dict[str, Any]:
        """Create update document for course section assets"""
        update_data = {}
        
        update_fields = ["sectionFolder", "sectionDocs", "sectionPDF", "sectionAssets"]
        
        for field in update_fields:
            if field in data:
                update_data[field] = data[field]
        
        if "courseId" in data:
            update_data["courseId"] = ObjectId(data["courseId"])
        
        if update_data:
            update_data["updatedAt"] = datetime.utcnow()
        
        return update_data
    
    @staticmethod
    def serialize_assets(assets_doc: Dict[str, Any]) -> Dict[str, Any]:
        """Serialize course section assets document for API response"""
        if not assets_doc:
            return None
        
        serialized = assets_doc.copy()
        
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
    def serialize_assets_list(assets_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Serialize list of course section assets documents"""
        return [CourseSectionAssetsModel.serialize_assets(assets) for assets in assets_list if assets]