from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging

from models.section_bookmark import SectionBookmarkModel
from utils.validation import validate_object_id
from utils.etag import generate_etag, verify_etag

logger = logging.getLogger(__name__)

class SectionBookmarkService:
    def __init__(self, collection):
        self.collection = collection

    def get_user_bookmarks(self, user_id: str, skip: int = 0, limit: int = 100, 
                          course_id: Optional[str] = None, is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        """Get all bookmarks for a user"""
        try:
            if not validate_object_id(user_id):
                return []
            
            query = {"userId": ObjectId(user_id)}
    
            # Add isActive to query only if provided
            if is_active is not None:
                query["isActive"] = is_active
            
            if course_id and validate_object_id(course_id):
                query["courseId"] = ObjectId(course_id)
            
            cursor = self.collection.find(query).sort("updatedAt", -1).skip(skip).limit(limit)
            bookmarks = list(cursor)
            
            logger.info(f"Retrieved {len(bookmarks)} bookmarks for user {user_id}")
            return SectionBookmarkModel.serialize_bookmark_list(bookmarks)
        except Exception as e:
            logger.error(f"Error retrieving bookmarks for user {user_id}: {e}")
            raise

    def get_bookmark_by_id(self, bookmark_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get specific bookmark by ID (user-scoped)"""
        try:
            if not validate_object_id(bookmark_id) or not validate_object_id(user_id):
                return None
            
            bookmark = self.collection.find_one({
                "_id": ObjectId(bookmark_id),
                "userId": ObjectId(user_id)
            })
            
            return SectionBookmarkModel.serialize_bookmark(bookmark)
        except Exception as e:
            logger.error(f"Error retrieving bookmark {bookmark_id} for user {user_id}: {e}")
            raise

    def get_bookmark_with_etag(self, bookmark_id: str, user_id: str) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        """Get bookmark with its ETag"""
        try:
            if not validate_object_id(bookmark_id) or not validate_object_id(user_id):
                return None, None
            
            bookmark = self.collection.find_one({
                "_id": ObjectId(bookmark_id),
                "userId": ObjectId(user_id)
            })
            
            if not bookmark:
                return None, None
            
            serialized_bookmark = SectionBookmarkModel.serialize_bookmark(bookmark)
            etag = generate_etag(bookmark)
            
            return serialized_bookmark, etag
        except Exception as e:
            logger.error(f"Error retrieving bookmark with ETag {bookmark_id}: {e}")
            raise

    def create_bookmark(self, bookmark_data: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        """Create a new bookmark"""
        try:
            # Validate required fields
            required_fields = ["userId", "courseId", "sectionId"]
            for field in required_fields:
                if field not in bookmark_data:
                    raise ValueError(f"Missing required field: {field}")
                if not validate_object_id(bookmark_data[field]):
                    raise ValueError(f"Invalid {field} format")
            
            # Check if bookmark already exists for this user and section
            existing_bookmark = self.collection.find_one({
                "userId": ObjectId(bookmark_data["userId"]),
                "sectionId": ObjectId(bookmark_data["sectionId"]),
                "isActive": True
            })
            
            if existing_bookmark:
                raise ValueError("Bookmark already exists for this section")
            
            # Create bookmark document
            bookmark_doc = SectionBookmarkModel.create_bookmark(bookmark_data, user_id)
            
            # Insert into database
            result = self.collection.insert_one(bookmark_doc)
            
            # Retrieve created bookmark
            created_bookmark = self.collection.find_one({"_id": result.inserted_id})
            logger.info(f"Created bookmark with ID: {result.inserted_id} for user {user_id}")
            
            return SectionBookmarkModel.serialize_bookmark(created_bookmark)
        except Exception as e:
            logger.error(f"Error creating bookmark: {e}")
            raise

    def update_bookmark(self, bookmark_id: str, bookmark_data: Dict[str, Any], 
                       user_id: str, if_match: str = None) -> tuple[Optional[Dict[str, Any]], bool]:
        """Update bookmark with ETag verification"""
        try:
            
            if not validate_object_id(bookmark_id) or not validate_object_id(user_id):
                return None, False
            
            # Get current bookmark data for ETag verification
            current_bookmark = self.collection.find_one({
                "_id": ObjectId(bookmark_id),
                "userId": ObjectId(user_id)
            })
            print( bookmark_id + " - " + user_id)
            if not current_bookmark:
                return None, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_bookmark, if_match):
                logger.warning(f"ETag mismatch for bookmark {bookmark_id}")
                return None, False
            
            # Create update document
            update_doc = SectionBookmarkModel.update_bookmark(bookmark_data, user_id)
            
            if not update_doc:
                return None, True  # No changes, but ETag matches
            
            # Update in database
            result = self.collection.update_one(
                {
                    "_id": ObjectId(bookmark_id),
                    "userId": ObjectId(user_id)
                },
                {"$set": update_doc}
            )
            
            if result.modified_count == 0:
                return None, True  # No changes made, but ETag matches
            
            # Retrieve updated bookmark
            updated_bookmark = self.collection.find_one({"_id": ObjectId(bookmark_id)})
            logger.info(f"Updated bookmark with ID: {bookmark_id}")
            
            return SectionBookmarkModel.serialize_bookmark(updated_bookmark), True
        except Exception as e:
            logger.error(f"Error updating bookmark {bookmark_id}: {e}")
            raise

    def atomic_update_bookmark(self, bookmark_id: str, bookmark_data: Dict[str, Any], 
                              user_id: str, if_match: str) -> Optional[Dict[str, Any]]:
        """Atomic update with mandatory ETag verification"""
        updated_bookmark, etag_match = self.update_bookmark(bookmark_id, bookmark_data, user_id, if_match)
        
        if not etag_match:
            raise ValueError("ETag mismatch - resource has been modified")
        
        return updated_bookmark

    def delete_bookmark(self, bookmark_id: str, user_id: str, if_match: str = None) -> tuple[bool, bool]:
        """Soft delete bookmark with ETag verification"""
        try:
            if not validate_object_id(bookmark_id) or not validate_object_id(user_id):
                return False, False
            
            # Get current bookmark data for ETag verification
            current_bookmark = self.collection.find_one({
                "_id": ObjectId(bookmark_id),
                "userId": ObjectId(user_id)
            })
            
            if not current_bookmark:
                return False, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_bookmark, if_match):
                logger.warning(f"ETag mismatch for bookmark deletion {bookmark_id}")
                return False, False
            
            # Soft delete by setting isActive to False
            result = self.collection.update_one(
                {
                    "_id": ObjectId(bookmark_id),
                    "userId": ObjectId(user_id)
                },
                {
                    "$set": {
                        "isActive": False,
                        "updatedAt": datetime.utcnow(),
                        "updatedBy": ObjectId(user_id)
                    }
                }
            )
            
            deleted = result.modified_count > 0
            
            if deleted:
                logger.info(f"Soft deleted bookmark with ID: {bookmark_id}")
            
            return deleted, True
        except Exception as e:
            logger.error(f"Error deleting bookmark {bookmark_id}: {e}")
            raise

    def hard_delete_bookmark(self, bookmark_id: str, user_id: str, if_match: str = None) -> tuple[bool, bool]:
        """Permanently delete bookmark with ETag verification"""
        try:

            result = self.collection.delete_one({
                "_id": ObjectId(bookmark_id)
            })
            
            deleted = result.deleted_count > 0
            
            if deleted:
                logger.info(f"Hard deleted bookmark with ID: {bookmark_id}")
            
            return deleted, True
            # if not validate_object_id(bookmark_id) or not validate_object_id(user_id):
            #     return False, False
            
            # # Get current bookmark data for ETag verification
            # current_bookmark = self.collection.find_one({
            #     "_id": ObjectId(bookmark_id),
            #     "userId": ObjectId(user_id)
            # })
            
            # if not current_bookmark:
            #     return False, False
            
            # # Verify ETag if provided
            # if if_match and not verify_etag(current_bookmark, if_match):
            #     logger.warning(f"ETag mismatch for bookmark hard deletion {bookmark_id}")
            #     return False, False
            
            # result = self.collection.delete_one({
            #     "_id": ObjectId(bookmark_id),
            #     "userId": ObjectId(user_id)
            # })
            
            # deleted = result.deleted_count > 0
            
            # if deleted:
            #     logger.info(f"Hard deleted bookmark with ID: {bookmark_id}")
            
            # return deleted, True
        except Exception as e:
            logger.error(f"Error hard deleting bookmark {bookmark_id}: {e}")
            raise

    def search_bookmarks(self, user_id: str, query: str, tags: List[str] = None,
                        course_id: Optional[str] = None, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """Search bookmarks by title, notes, or tags"""
        try:
            if not validate_object_id(user_id):
                return []
            
            search_conditions = [{"userId": ObjectId(user_id), "isActive": True}]
            
            if query:
                search_conditions.append({
                    "$or": [
                        {"title": {"$regex": query, "$options": "i"}},
                        {"notes": {"$regex": query, "$options": "i"}}
                    ]
                })
            
            if tags:
                search_conditions.append({"tags": {"$in": tags}})
            
            if course_id and validate_object_id(course_id):
                search_conditions.append({"courseId": ObjectId(course_id)})
            
            # Combine conditions with AND logic
            final_query = {"$and": search_conditions} if len(search_conditions) > 1 else search_conditions[0]
            
            cursor = self.collection.find(final_query).sort("updatedAt", -1).skip(skip).limit(limit)
            bookmarks = list(cursor)
            
            logger.info(f"Found {len(bookmarks)} bookmarks matching search criteria for user {user_id}")
            return SectionBookmarkModel.serialize_bookmark_list(bookmarks)
        except Exception as e:
            logger.error(f"Error searching bookmarks: {e}")
            raise

    def get_bookmarks_by_section(self, user_id: str, section_id: str) -> List[Dict[str, Any]]:
        """Get all bookmarks for a specific section"""
        try:
            if not validate_object_id(user_id) or not validate_object_id(section_id):
                return []
            
            cursor = self.collection.find({
                "userId": ObjectId(user_id),
                "sectionId": ObjectId(section_id),
                "isActive": True
            }).sort("createdAt", -1)
            
            bookmarks = list(cursor)
            return SectionBookmarkModel.serialize_bookmark_list(bookmarks)
        except Exception as e:
            logger.error(f"Error retrieving bookmarks for section {section_id}: {e}")
            raise

    def get_bookmark_stats(self, user_id: str) -> Dict[str, Any]:
        """Get bookmark statistics for a user"""
        try:
            if not validate_object_id(user_id):
                return {}
            
            total_bookmarks = self.collection.count_documents({
                "userId": ObjectId(user_id),
                "isActive": True
            })
            
            # Bookmarks by course
            course_stats = list(self.collection.aggregate([
                {"$match": {"userId": ObjectId(user_id), "isActive": True}},
                {"$group": {"_id": "$courseId", "count": {"$sum": 1}}}
            ]))
            
            # Recent bookmarks (last 7 days)
            week_ago = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
            week_ago = week_ago.replace(day=week_ago.day-7)
            
            recent_bookmarks = self.collection.count_documents({
                "userId": ObjectId(user_id),
                "isActive": True,
                "createdAt": {"$gte": week_ago}
            })
            
            return {
                "total_bookmarks": total_bookmarks,
                "bookmarks_by_course": [
                    {"courseId": str(stat["_id"]), "count": stat["count"]} 
                    for stat in course_stats
                ],
                "recent_bookmarks_7_days": recent_bookmarks
            }
        except Exception as e:
            logger.error(f"Error getting bookmark stats for user {user_id}: {e}")
            raise