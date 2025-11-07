from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging

from models.course_content import CourseContentModel
from utils.validation import validate_course_content_data, validate_object_id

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

    def get_contents_by_course(self, course_id: str) -> List[Dict[str, Any]]:
        try:
            if not validate_object_id(course_id):
                return []
            cursor = self.collection.find({"courseId": ObjectId(course_id)})
            contents = list(cursor)
            logger.info(f"Retrieved {len(contents)} contents for course {course_id}")
            return CourseContentModel.serialize_content_list(contents)
        except Exception as e:
            logger.error(f"Error retrieving contents for course {course_id}: {e}")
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

    def update_content(self, content_id: str, content_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        try:
            if not validate_object_id(content_id):
                return None
            
            # Create update document
            update_doc = CourseContentModel.update_content(content_data)
            
            if not update_doc:
                return None
            
            # Update in database
            result = self.collection.update_one(
                {"_id": ObjectId(content_id)},
                {"$set": update_doc}
            )
            
            if result.modified_count == 0:
                return None
            
            # Retrieve updated content
            updated_content = self.collection.find_one({"_id": ObjectId(content_id)})
            logger.info(f"Updated course content with ID: {content_id}")
            
            return CourseContentModel.serialize_content(updated_content)
        except Exception as e:
            logger.error(f"Error updating course content {content_id}: {e}")
            raise

    def delete_content(self, content_id: str) -> bool:
        try:
            if not validate_object_id(content_id):
                return False
            
            result = self.collection.delete_one({"_id": ObjectId(content_id)})
            deleted = result.deleted_count > 0
            
            if deleted:
                logger.info(f"Deleted course content with ID: {content_id}")
            
            return deleted
        except Exception as e:
            logger.error(f"Error deleting course content {content_id}: {e}")
            raise