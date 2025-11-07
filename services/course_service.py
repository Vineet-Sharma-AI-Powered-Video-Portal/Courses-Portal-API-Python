from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging

from models.course import CourseModel
from utils.validation import validate_course_data, validate_object_id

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

    def update_course(self, course_id: str, course_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        try:
            if not validate_object_id(course_id):
                return None
            
            # Create update document
            update_doc = CourseModel.update_course(course_data)
            
            if not update_doc:
                return None
            
            # Update in database
            result = self.collection.update_one(
                {"_id": ObjectId(course_id)},
                {"$set": update_doc}
            )
            
            if result.modified_count == 0:
                return None
            
            # Retrieve updated course
            updated_course = self.collection.find_one({"_id": ObjectId(course_id)})
            logger.info(f"Updated course with ID: {course_id}")
            
            return CourseModel.serialize_course(updated_course)
        except Exception as e:
            logger.error(f"Error updating course {course_id}: {e}")
            raise

    def delete_course(self, course_id: str) -> bool:
        try:
            if not validate_object_id(course_id):
                return False
            
            result = self.collection.delete_one({"_id": ObjectId(course_id)})
            deleted = result.deleted_count > 0
            
            if deleted:
                logger.info(f"Deleted course with ID: {course_id}")
            
            return deleted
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