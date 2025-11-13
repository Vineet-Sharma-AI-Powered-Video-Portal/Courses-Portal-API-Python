from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime

from models.course import CourseModel
from utils.validation import validate_course_data, validate_object_id
from utils.etag import generate_etag, verify_etag

logger = logging.getLogger(__name__)

class CourseService:
    def __init__(self, collection):
        self.collection = collection

    def get_all_courses(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        try:
            cursor = self.collection.find().skip(skip).limit(limit)
            courses = list(cursor)
            logger.info(f"Retrieved {len(courses)} courses")
            return CourseModel.serialize_course_list(courses)
        except Exception as e:
            logger.error(f"Error retrieving courses: {e}")
            raise

    def get_course_by_id(self, course_id: str) -> Optional[Dict[str, Any]]:
        try:
            if not validate_object_id(course_id):
                return None
            course = self.collection.find_one({"_id": ObjectId(course_id)})
            return CourseModel.serialize_course(course)
        except Exception as e:
            logger.error(f"Error retrieving course {course_id}: {e}")
            raise

    def get_course_with_etag(self, course_id: str) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        Get course with its ETag
        Returns (course_data, etag) tuple
        """
        try:
            if not validate_object_id(course_id):
                return None, None
            
            course = self.collection.find_one({"_id": ObjectId(course_id)})
            if not course:
                return None, None
            
            serialized_course = CourseModel.serialize_course(course)
            etag = generate_etag(course)
            
            return serialized_course, etag
        except Exception as e:
            logger.error(f"Error retrieving course with ETag {course_id}: {e}")
            raise

    def create_course(self, course_data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            # Validate and clean data
            validated_data = validate_course_data(course_data)
            
            # Create course document
            course_doc = CourseModel.create_course(validated_data)
            
            # Insert into database
            result = self.collection.insert_one(course_doc)
            
            # Retrieve created course
            created_course = self.collection.find_one({"_id": result.inserted_id})
            logger.info(f"Created course with ID: {result.inserted_id}")
            
            return CourseModel.serialize_course(created_course)
        except Exception as e:
            logger.error(f"Error creating course: {e}")
            raise

    def update_course(self, course_id: str, course_data: Dict[str, Any], if_match: str = None) -> tuple[Optional[Dict[str, Any]], bool]:
        """
        Update course with ETag verification
        Returns (updated_course, is_etag_match) tuple
        """
        try:
            if not validate_object_id(course_id):
                return None, False
            
            # Get current course data for ETag verification
            current_course = self.collection.find_one({"_id": ObjectId(course_id)})
            if not current_course:
                return None, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_course, if_match):
                logger.warning(f"ETag mismatch for course {course_id}")
                return None, False
            
            # Create update document
            update_doc = CourseModel.update_course(course_data)
            
            if not update_doc:
                return None, True  # No changes, but ETag matches
            
            # Update in database
            result = self.collection.update_one(
                {"_id": ObjectId(course_id)},
                {"$set": update_doc}
            )
            
            if result.modified_count == 0:
                return None, True  # No changes made, but ETag matches
            
            # Retrieve updated course
            updated_course = self.collection.find_one({"_id": ObjectId(course_id)})
            logger.info(f"Updated course with ID: {course_id}")
            
            return CourseModel.serialize_course(updated_course), True
        except Exception as e:
            logger.error(f"Error updating course {course_id}: {e}")
            raise

    def atomic_update_course(self, course_id: str, course_data: Dict[str, Any], if_match: str) -> Optional[Dict[str, Any]]:
        """
        Atomic update with mandatory ETag verification
        Raises exception on ETag mismatch
        """
        updated_course, etag_match = self.update_course(course_id, course_data, if_match)
        
        if not etag_match:
            raise ValueError("ETag mismatch - resource has been modified")
        
        return updated_course

    def delete_course(self, course_id: str, if_match: str = None) -> tuple[bool, bool]:
        """
        Delete course with ETag verification
        Returns (deleted, is_etag_match) tuple
        """
        try:
            if not validate_object_id(course_id):
                return False, False
            
            # Get current course data for ETag verification
            current_course = self.collection.find_one({"_id": ObjectId(course_id)})
            if not current_course:
                return False, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_course, if_match):
                logger.warning(f"ETag mismatch for course deletion {course_id}")
                return False, False
            
            result = self.collection.delete_one({"_id": ObjectId(course_id)})
            deleted = result.deleted_count > 0
            
            if deleted:
                logger.info(f"Deleted course with ID: {course_id}")
            
            return deleted, True
        except Exception as e:
            logger.error(f"Error deleting course {course_id}: {e}")
            raise

    def search_courses(self, query: str) -> List[Dict[str, Any]]:
        try:
            cursor = self.collection.find({
                "$or": [
                    {"title": {"$regex": query, "$options": "i"}},
                    {"key": {"$regex": query, "$options": "i"}},
                    {"folderName": {"$regex": query, "$options": "i"}}
                ]
            })
            courses = list(cursor)
            logger.info(f"Found {len(courses)} courses matching query: {query}")
            return CourseModel.serialize_course_list(courses)
        except Exception as e:
            logger.error(f"Error searching courses: {e}")
            raise