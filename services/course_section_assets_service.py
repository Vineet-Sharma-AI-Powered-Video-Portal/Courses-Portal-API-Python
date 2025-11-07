from bson import ObjectId
from typing import List, Optional
from pymongo.collection import Collection
from datetime import datetime
import logging

from models.course_section_assets import CourseSectionAssets, CourseSectionAssetsCreate, CourseSectionAssetsUpdate

logger = logging.getLogger(__name__)

class CourseSectionAssetsService:
    def __init__(self, collection: Collection):
        self.collection = collection

    async def get_all_assets(self, skip: int = 0, limit: int = 100) -> List[CourseSectionAssets]:
        try:
            cursor = self.collection.find().skip(skip).limit(limit)
            assets = []
            for doc in cursor:
                assets.append(CourseSectionAssets(**doc))
            logger.info(f"Retrieved {len(assets)} course section assets")
            return assets
        except Exception as e:
            logger.error(f"Error retrieving course section assets: {e}")
            raise

    async def get_assets_by_id(self, assets_id: str) -> Optional[CourseSectionAssets]:
        try:
            if not ObjectId.is_valid(assets_id):
                return None
            doc = self.collection.find_one({"_id": ObjectId(assets_id)})
            return CourseSectionAssets(**doc) if doc else None
        except Exception as e:
            logger.error(f"Error retrieving course section assets {assets_id}: {e}")
            raise

    async def get_assets_by_course(self, course_id: str) -> List[CourseSectionAssets]:
        try:
            if not ObjectId.is_valid(course_id):
                return []
            cursor = self.collection.find({"courseId": ObjectId(course_id)})
            assets = [CourseSectionAssets(**doc) for doc in cursor]
            logger.info(f"Retrieved {len(assets)} section assets for course {course_id}")
            return assets
        except Exception as e:
            logger.error(f"Error retrieving section assets for course {course_id}: {e}")
            raise

    async def create_assets(self, assets: CourseSectionAssetsCreate) -> CourseSectionAssets:
        try:
            assets_data = assets.dict()
            assets_data["createdAt"] = datetime.utcnow()
            assets_data["updatedAt"] = datetime.utcnow()
            
            result = self.collection.insert_one(assets_data)
            created_assets = self.collection.find_one({"_id": result.inserted_id})
            logger.info(f"Created course section assets with ID: {result.inserted_id}")
            return CourseSectionAssets(**created_assets)
        except Exception as e:
            logger.error(f"Error creating course section assets: {e}")
            raise

    async def update_assets(self, assets_id: str, assets: CourseSectionAssetsUpdate) -> Optional[CourseSectionAssets]:
        try:
            if not ObjectId.is_valid(assets_id):
                return None
            
            update_data = {k: v for k, v in assets.dict(exclude_unset=True).items()}
            update_data["updatedAt"] = datetime.utcnow()
            
            result = self.collection.update_one(
                {"_id": ObjectId(assets_id)},
                {"$set": update_data}
            )
            
            if result.modified_count == 0:
                return None
                
            updated_assets = self.collection.find_one({"_id": ObjectId(assets_id)})
            logger.info(f"Updated course section assets with ID: {assets_id}")
            return CourseSectionAssets(**updated_assets) if updated_assets else None
        except Exception as e:
            logger.error(f"Error updating course section assets {assets_id}: {e}")
            raise

    async def delete_assets(self, assets_id: str) -> bool:
        try:
            if not ObjectId.is_valid(assets_id):
                return False
                
            result = self.collection.delete_one({"_id": ObjectId(assets_id)})
            deleted = result.deleted_count > 0
            if deleted:
                logger.info(f"Deleted course section assets with ID: {assets_id}")
            return deleted
        except Exception as e:
            logger.error(f"Error deleting course section assets {assets_id}: {e}")
            raise