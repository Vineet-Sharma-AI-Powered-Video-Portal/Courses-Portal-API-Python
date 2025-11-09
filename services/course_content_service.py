from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging

from models.course_content import CourseContentModel
from utils.validation import validate_course_content_data, validate_object_id
from utils.etag import generate_etag, verify_etag

logger = logging.getLogger(__name__)

class CourseContentService:
    def __init__(self, collection):
        self.collection = collection

    def get_all_contents(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        try:
            cursor = self.collection.find().skip(skip).limit(limit)
            contents = list(cursor)
            logger.info(f"Retrieved {len(contents)} course contents")
            return CourseContentModel.serialize_content_list(contents)
        except Exception as e:
            logger.error(f"Error retrieving course contents: {e}")
            raise

    def get_content_by_id(self, content_id: str) -> Optional[Dict[str, Any]]:
        try:
            if not validate_object_id(content_id):
                return None
            content = self.collection.find_one({"_id": ObjectId(content_id)})
            return CourseContentModel.serialize_content(content)
        except Exception as e:
            logger.error(f"Error retrieving course content {content_id}: {e}")
            raise

    def get_content_with_etag(self, content_id: str) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        Get course content with its ETag
        Returns (content_data, etag) tuple
        """
        try:
            if not validate_object_id(content_id):
                return None, None
            
            content = self.collection.find_one({"_id": ObjectId(content_id)})
            if not content:
                return None, None
            
            serialized_content = CourseContentModel.serialize_content(content)
            etag = generate_etag(content)
            
            return serialized_content, etag
        except Exception as e:
            logger.error(f"Error retrieving course content with ETag {content_id}: {e}")
            raise

    def create_content(self, content_data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            # Validate and clean data
            validated_data = validate_course_content_data(content_data)
            
            # Create content document
            content_doc = CourseContentModel.create_content(validated_data)
            
            # Insert into database
            result = self.collection.insert_one(content_doc)
            
            # Retrieve created content
            created_content = self.collection.find_one({"_id": result.inserted_id})
            logger.info(f"Created course content with ID: {result.inserted_id}")
            
            return CourseContentModel.serialize_content(created_content)
        except Exception as e:
            logger.error(f"Error creating course content: {e}")
            raise

    def update_content(self, content_id: str, content_data: Dict[str, Any], if_match: str = None) -> tuple[Optional[Dict[str, Any]], bool]:
        """
        Update course content with ETag verification
        Returns (updated_content, is_etag_match) tuple
        """
        try:
            if not validate_object_id(content_id):
                return None, False
            
            # Get current content data for ETag verification
            current_content = self.collection.find_one({"_id": ObjectId(content_id)})
            if not current_content:
                return None, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_content, if_match):
                logger.warning(f"ETag mismatch for course content {content_id}")
                return None, False
            
            # Create update document
            update_doc = CourseContentModel.update_content(content_data)
            
            if not update_doc:
                return None, True  # No changes, but ETag matches
            
            # Update in database
            result = self.collection.update_one(
                {"_id": ObjectId(content_id)},
                {"$set": update_doc}
            )
            
            if result.modified_count == 0:
                return None, True  # No changes made, but ETag matches
            
            # Retrieve updated content
            updated_content = self.collection.find_one({"_id": ObjectId(content_id)})
            logger.info(f"Updated course content with ID: {content_id}")
            
            return CourseContentModel.serialize_content(updated_content), True
        except Exception as e:
            logger.error(f"Error updating course content {content_id}: {e}")
            raise

    def atomic_update_content(self, content_id: str, content_data: Dict[str, Any], if_match: str) -> Optional[Dict[str, Any]]:
        """
        Atomic update with mandatory ETag verification
        Raises exception on ETag mismatch
        """
        updated_content, etag_match = self.update_content(content_id, content_data, if_match)
        
        if not etag_match:
            raise ValueError("ETag mismatch - resource has been modified")
        
        return updated_content

    def delete_content(self, content_id: str, if_match: str = None) -> tuple[bool, bool]:
        """
        Delete course content with ETag verification
        Returns (deleted, is_etag_match) tuple
        """
        try:
            if not validate_object_id(content_id):
                return False, False
            
            # Get current content data for ETag verification
            current_content = self.collection.find_one({"_id": ObjectId(content_id)})
            if not current_content:
                return False, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_content, if_match):
                logger.warning(f"ETag mismatch for course content deletion {content_id}")
                return False, False
            
            result = self.collection.delete_one({"_id": ObjectId(content_id)})
            deleted = result.deleted_count > 0
            
            if deleted:
                logger.info(f"Deleted course content with ID: {content_id}")
            
            return deleted, True
        except Exception as e:
            logger.error(f"Error deleting course content {content_id}: {e}")
            raise