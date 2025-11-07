from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging

from models.course_section_assets import CourseSectionAssetsModel
from utils.validation import validate_section_assets_data, validate_object_id

logger = logging.getLogger(__name__)

class CourseSectionAssetsService:
    def __init__(self, collection):
        self.collection = collection

    def get_all_assets(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        try:
            cursor = self.collection.find().skip(skip).limit(limit)
            assets_list = list(cursor)
            logger.info(f"Retrieved {len(assets_list)} course section assets")
            return CourseSectionAssetsModel.serialize_assets_list(assets_list)
        except Exception as e:
            logger.error(f"Error retrieving course section assets: {e}")
            raise

    def get_assets_by_id(self, assets_id: str) -> Optional[Dict[str, Any]]:
        try:
            if not validate_object_id(assets_id):
                return None
            assets = self.collection.find_one({"_id": ObjectId(assets_id)})
            return CourseSectionAssetsModel.serialize_assets(assets)
        except Exception as e:
            logger.error(f"Error retrieving course section assets {assets_id}: {e}")
            raise

    def get_assets_by_course(self, course_id: str) -> List[Dict[str, Any]]:
        try:
            if not validate_object_id(course_id):
                return []
            cursor = self.collection.find({"courseId": ObjectId(course_id)})
            assets_list = list(cursor)
            logger.info(f"Retrieved {len(assets_list)} section assets for course {course_id}")
            return CourseSectionAssetsModel.serialize_assets_list(assets_list)
        except Exception as e:
            logger.error(f"Error retrieving section assets for course {course_id}: {e}")
            raise

    def create_assets(self, assets_data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            # Validate and clean data
            validated_data = validate_section_assets_data(assets_data)
            
            # Create assets document
            assets_doc = CourseSectionAssetsModel.create_assets(validated_data)
            
            # Insert into database
            result = self.collection.insert_one(assets_doc)
            
            # Retrieve created assets
            created_assets = self.collection.find_one({"_id": result.inserted_id})
            logger.info(f"Created course section assets with ID: {result.inserted_id}")
            
            return CourseSectionAssetsModel.serialize_assets(created_assets)
        except Exception as e:
            logger.error(f"Error creating course section assets: {e}")
            raise

    def update_assets(self, assets_id: str, assets_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        try:
            if not validate_object_id(assets_id):
                return None
            
            # Create update document
            update_doc = CourseSectionAssetsModel.update_assets(assets_data)
            
            if not update_doc:
                return None
            
            # Update in database
            result = self.collection.update_one(
                {"_id": ObjectId(assets_id)},
                {"$set": update_doc}
            )
            
            if result.modified_count == 0:
                return None
            
            # Retrieve updated assets
            updated_assets = self.collection.find_one({"_id": ObjectId(assets_id)})
            logger.info(f"Updated course section assets with ID: {assets_id}")
            
            return CourseSectionAssetsModel.serialize_assets(updated_assets)
        except Exception as e:
            logger.error(f"Error updating course section assets {assets_id}: {e}")
            raise

    def delete_assets(self, assets_id: str) -> bool:
        try:
            if not validate_object_id(assets_id):
                return False
            
            result = self.collection.delete_one({"_id": ObjectId(assets_id)})
            deleted = result.deleted_count > 0
            
            if deleted:
                logger.info(f"Deleted course section assets with ID: {assets_id}")
            
            return deleted
        except Exception as e:
            logger.error(f"Error deleting course section assets {assets_id}: {e}")
            raise