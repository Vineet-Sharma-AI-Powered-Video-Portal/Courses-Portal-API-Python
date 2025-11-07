from bson import ObjectId
from typing import List, Optional
from pymongo.collection import Collection
from datetime import datetime
import logging

from models.course_content import CourseContent, CourseContentCreate, CourseContentUpdate

logger = logging.getLogger(__name__)

class CourseContentService:
    def __init__(self, collection: Collection):
        self.collection = collection

    async def get_all_contents(self, skip: int = 0, limit: int = 100) -> List[CourseContent]:
        try:
            cursor = self.collection.find().skip(skip).limit(limit)
            contents = []
            for doc in cursor:
                contents.append(CourseContent(**doc))
            logger.info(f"Retrieved {len(contents)} course contents")
            return contents
        except Exception as e:
            logger.error(f"Error retrieving course contents: {e}")
            raise

    async def get_content_by_id(self, content_id: str) -> Optional[CourseContent]:
        try:
            if not ObjectId.is_valid(content_id):
                return None
            doc = self.collection.find_one({"_id": ObjectId(content_id)})
            return CourseContent(**doc) if doc else None
        except Exception as e:
            logger.error(f"Error retrieving course content {content_id}: {e}")
            raise

    async def get_contents_by_course(self, course_id: str) -> List[CourseContent]:
        try:
            if not ObjectId.is_valid(course_id):
                return []
            cursor = self.collection.find({"courseId": ObjectId(course_id)})
            contents = [CourseContent(**doc) for doc in cursor]
            logger.info(f"Retrieved {len(contents)} contents for course {course_id}")
            return contents
        except Exception as e:
            logger.error(f"Error retrieving contents for course {course_id}: {e}")
            raise

    async def create_content(self, content: CourseContentCreate) -> CourseContent:
        try:
            content_data = content.dict()
            content_data["createdAt"] = datetime.utcnow()
            content_data["updatedAt"] = datetime.utcnow()
            
            result = self.collection.insert_one(content_data)
            created_content = self.collection.find_one({"_id": result.inserted_id})
            logger.info(f"Created course content with ID: {result.inserted_id}")
            return CourseContent(**created_content)
        except Exception as e:
            logger.error(f"Error creating course content: {e}")
            raise

    async def update_content(self, content_id: str, content: CourseContentUpdate) -> Optional[CourseContent]:
        try:
            if not ObjectId.is_valid(content_id):
                return None
            
            update_data = {k: v for k, v in content.dict(exclude_unset=True).items()}
            update_data["updatedAt"] = datetime.utcnow()
            
            result = self.collection.update_one(
                {"_id": ObjectId(content_id)},
                {"$set": update_data}
            )
            
            if result.modified_count == 0:
                return None
                
            updated_content = self.collection.find_one({"_id": ObjectId(content_id)})
            logger.info(f"Updated course content with ID: {content_id}")
            return CourseContent(**updated_content) if updated_content else None
        except Exception as e:
            logger.error(f"Error updating course content {content_id}: {e}")
            raise

    async def delete_content(self, content_id: str) -> bool:
        try:
            if not ObjectId.is_valid(content_id):
                return False
                
            result = self.collection.delete_one({"_id": ObjectId(content_id)})
            deleted = result.deleted_count > 0
            if deleted:
                logger.info(f"Deleted course content with ID: {content_id}")
            return deleted
        except Exception as e:
            logger.error(f"Error deleting course content {content_id}: {e}")
            raise