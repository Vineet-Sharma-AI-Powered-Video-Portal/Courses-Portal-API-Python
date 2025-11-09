from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging

from models.course_section_assets import CourseSectionAssetsModel
from utils.validation import validate_section_assets_data, validate_object_id
from utils.etag import generate_etag, verify_etag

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

    def get_assets_with_etag(self, assets_id: str) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        Get course section assets with its ETag
        Returns (assets_data, etag) tuple
        """
        try:
            if not validate_object_id(assets_id):
                return None, None
            
            assets = self.collection.find_one({"_id": ObjectId(assets_id)})
            if not assets:
                return None, None
            
            serialized_assets = CourseSectionAssetsModel.serialize_assets(assets)
            etag = generate_etag(assets)
            
            return serialized_assets, etag
        except Exception as e:
            logger.error(f"Error retrieving course section assets with ETag {assets_id}: {e}")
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

    def update_assets(self, assets_id: str, assets_data: Dict[str, Any], if_match: str = None) -> tuple[Optional[Dict[str, Any]], bool]:
        """
        Update course section assets with ETag verification
        Returns (updated_assets, is_etag_match) tuple
        """
        try:
            if not validate_object_id(assets_id):
                return None, False
            
            # Get current assets data for ETag verification
            current_assets = self.collection.find_one({"_id": ObjectId(assets_id)})
            if not current_assets:
                return None, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_assets, if_match):
                logger.warning(f"ETag mismatch for course section assets {assets_id}")
                return None, False
            
            # Create update document
            update_doc = CourseSectionAssetsModel.update_assets(assets_data)
            
            if not update_doc:
                return None, True  # No changes, but ETag matches
            
            # Update in database
            result = self.collection.update_one(
                {"_id": ObjectId(assets_id)},
                {"$set": update_doc}
            )
            
            if result.modified_count == 0:
                return None, True  # No changes made, but ETag matches
            
            # Retrieve updated assets
            updated_assets = self.collection.find_one({"_id": ObjectId(assets_id)})
            logger.info(f"Updated course section assets with ID: {assets_id}")
            
            return CourseSectionAssetsModel.serialize_assets(updated_assets), True
        except Exception as e:
            logger.error(f"Error updating course section assets {assets_id}: {e}")
            raise

    def atomic_update_assets(self, assets_id: str, assets_data: Dict[str, Any], if_match: str) -> Optional[Dict[str, Any]]:
        """
        Atomic update with mandatory ETag verification
        Raises exception on ETag mismatch
        """
        updated_assets, etag_match = self.update_assets(assets_id, assets_data, if_match)
        
        if not etag_match:
            raise ValueError("ETag mismatch - resource has been modified")
        
        return updated_assets

    def delete_assets(self, assets_id: str, if_match: str = None) -> tuple[bool, bool]:
        """
        Delete course section assets with ETag verification
        Returns (deleted, is_etag_match) tuple
        """
        try:
            if not validate_object_id(assets_id):
                return False, False
            
            # Get current assets data for ETag verification
            current_assets = self.collection.find_one({"_id": ObjectId(assets_id)})
            if not current_assets:
                return False, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_assets, if_match):
                logger.warning(f"ETag mismatch for course section assets deletion {assets_id}")
                return False, False
            
            result = self.collection.delete_one({"_id": ObjectId(assets_id)})
            deleted = result.deleted_count > 0
            
            if deleted:
                logger.info(f"Deleted course section assets with ID: {assets_id}")
            
            return deleted, True
        except Exception as e:
            logger.error(f"Error deleting course section assets {assets_id}: {e}")
            raise