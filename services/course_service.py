from bson import ObjectId
from typing import List, Optional
from pymongo.collection import Collection
from datetime import datetime
import logging

from models.course import Course, CourseCreate, CourseUpdate

logger = logging.getLogger(__name__)

class CourseService:
    def __init__(self, collection: Collection):
        self.collection = collection

    async def get_all_courses(self, skip: int = 0, limit: int = 100) -> List[Course]:
        try:
            cursor = self.collection.find().skip(skip).limit(limit)
            courses = []
            for doc in cursor:
                courses.append(Course(**doc))
            logger.info(f"Retrieved {len(courses)} courses")
            return courses
        except Exception as e:
            logger.error(f"Error retrieving courses: {e}")
            raise

    async def get_course_by_id(self, course_id: str) -> Optional[Course]:
        try:
            if not ObjectId.is_valid(course_id):
                return None
            doc = self.collection.find_one({"_id": ObjectId(course_id)})
            return Course(**doc) if doc else None
        except Exception as e:
            logger.error(f"Error retrieving course {course_id}: {e}")
            raise

    async def create_course(self, course: CourseCreate) -> Course:
        try:
            course_data = course.dict()
            course_data["createdAt"] = datetime.utcnow()
            course_data["updatedAt"] = datetime.utcnow()
            
            result = self.collection.insert_one(course_data)
            created_course = self.collection.find_one({"_id": result.inserted_id})
            logger.info(f"Created course with ID: {result.inserted_id}")
            return Course(**created_course)
        except Exception as e:
            logger.error(f"Error creating course: {e}")
            raise

    async def update_course(self, course_id: str, course: CourseUpdate) -> Optional[Course]:
        try:
            if not ObjectId.is_valid(course_id):
                return None
            
            update_data = {k: v for k, v in course.dict(exclude_unset=True).items()}
            update_data["updatedAt"] = datetime.utcnow()
            
            result = self.collection.update_one(
                {"_id": ObjectId(course_id)},
                {"$set": update_data}
            )
            
            if result.modified_count == 0:
                return None
                
            updated_course = self.collection.find_one({"_id": ObjectId(course_id)})
            logger.info(f"Updated course with ID: {course_id}")
            return Course(**updated_course) if updated_course else None
        except Exception as e:
            logger.error(f"Error updating course {course_id}: {e}")
            raise

    async def delete_course(self, course_id: str) -> bool:
        try:
            if not ObjectId.is_valid(course_id):
                return False
                
            result = self.collection.delete_one({"_id": ObjectId(course_id)})
            deleted = result.deleted_count > 0
            if deleted:
                logger.info(f"Deleted course with ID: {course_id}")
            return deleted
        except Exception as e:
            logger.error(f"Error deleting course {course_id}: {e}")
            raise

    async def search_courses(self, query: str) -> List[Course]:
        try:
            cursor = self.collection.find({
                "$or": [
                    {"title": {"$regex": query, "$options": "i"}},
                    {"key": {"$regex": query, "$options": "i"}},
                    {"folderName": {"$regex": query, "$options": "i"}}
                ]
            })
            courses = [Course(**doc) for doc in cursor]
            logger.info(f"Found {len(courses)} courses matching query: {query}")
            return courses
        except Exception as e:
            logger.error(f"Error searching courses: {e}")
            raise