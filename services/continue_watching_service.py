from bson import ObjectId
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime, timedelta

from models.continue_watching import ContinueWatchingModel
from utils.validation import validate_object_id
from utils.etag import generate_etag, verify_etag

logger = logging.getLogger(__name__)

class ContinueWatchingService:
    def __init__(self, collection):
        self.collection = collection

    def get_user_continue_watching(self, user_id: str, limit: int = 20, 
                                  include_completed: bool = False) -> List[Dict[str, Any]]:
        """Get continue watching items for a user, sorted by last watched"""
        try:
            if not validate_object_id(user_id):
                return []
            
            query = {"userId": ObjectId(user_id), "isActive": True}
            
            if not include_completed:
                query["completed"] = False
            
            # Only include items watched in the last 30 days
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)
            query["lastWatchedAt"] = {"$gte": thirty_days_ago}
            
            cursor = self.collection.find(query).sort("lastWatchedAt", -1).limit(limit)
            progress_items = list(cursor)
            
            logger.info(f"Retrieved {len(progress_items)} continue watching items for user {user_id}")
            return ContinueWatchingModel.serialize_watch_progress_list(progress_items)
        except Exception as e:
            logger.error(f"Error retrieving continue watching for user {user_id}: {e}")
            raise

    def get_watch_progress_by_content(self, user_id: str, content_id: str) -> Optional[Dict[str, Any]]:
        """Get watch progress for specific content"""
        try:
            if not validate_object_id(user_id) or not validate_object_id(content_id):
                return None
            
            progress = self.collection.find_one({
                "userId": ObjectId(user_id),
                "contentId": ObjectId(content_id),
                "isActive": True
            })
            
            return ContinueWatchingModel.serialize_watch_progress(progress)
        except Exception as e:
            logger.error(f"Error retrieving watch progress for content {content_id}: {e}")
            raise

    def get_watch_progress_with_etag(self, progress_id: str, user_id: str) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        """Get watch progress with its ETag"""
        try:
            if not validate_object_id(progress_id) or not validate_object_id(user_id):
                return None, None
            
            progress = self.collection.find_one({
                "_id": ObjectId(progress_id),
                "userId": ObjectId(user_id)
            })
            
            if not progress:
                return None, None
            
            serialized_progress = ContinueWatchingModel.serialize_watch_progress(progress)
            etag = generate_etag(progress)
            
            return serialized_progress, etag
        except Exception as e:
            logger.error(f"Error retrieving watch progress with ETag {progress_id}: {e}")
            raise

    def upsert_watch_progress(self, progress_data: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        """Create or update watch progress"""
        try:
            # Validate required fields
            required_fields = ["userId", "courseId", "sectionId", "contentId"]
            for field in required_fields:
                if field not in progress_data:
                    raise ValueError(f"Missing required field: {field}")
                if not validate_object_id(progress_data[field]):
                    raise ValueError(f"Invalid {field} format")
            
            # Check if progress already exists for this user and content
            existing_progress = self.collection.find_one({
                "userId": ObjectId(progress_data["userId"]),
                "contentId": ObjectId(progress_data["contentId"]),
                "isActive": True
            })
            
            if existing_progress:
                # Update existing progress
                update_doc = ContinueWatchingModel.update_watch_progress(progress_data, user_id)
                
                result = self.collection.update_one(
                    {"_id": existing_progress["_id"]},
                    {"$set": update_doc}
                )
                
                if result.modified_count > 0:
                    updated_progress = self.collection.find_one({"_id": existing_progress["_id"]})
                    logger.info(f"Updated watch progress for content {progress_data['contentId']}")
                    return ContinueWatchingModel.serialize_watch_progress(updated_progress)
                else:
                    return ContinueWatchingModel.serialize_watch_progress(existing_progress)
            else:
                # Create new progress document
                progress_doc = ContinueWatchingModel.create_watch_progress(progress_data, user_id)
                
                result = self.collection.insert_one(progress_doc)
                created_progress = self.collection.find_one({"_id": result.inserted_id})
                logger.info(f"Created watch progress for content {progress_data['contentId']}")
                
                return ContinueWatchingModel.serialize_watch_progress(created_progress)
                
        except Exception as e:
            logger.error(f"Error upserting watch progress: {e}")
            raise

    def update_watch_progress(self, progress_id: str, progress_data: Dict[str, Any], 
                            user_id: str, if_match: str = None) -> tuple[Optional[Dict[str, Any]], bool]:
        """Update watch progress with ETag verification"""
        try:
            if not validate_object_id(progress_id) or not validate_object_id(user_id):
                return None, False
            
            # Get current progress data for ETag verification
            current_progress = self.collection.find_one({
                "_id": ObjectId(progress_id),
                "userId": ObjectId(user_id)
            })
            
            if not current_progress:
                return None, False
            
            # Verify ETag if provided
            if if_match and not verify_etag(current_progress, if_match):
                logger.warning(f"ETag mismatch for watch progress {progress_id}")
                return None, False
            
            # Create update document
            update_doc = ContinueWatchingModel.update_watch_progress(progress_data, user_id)
            
            if not update_doc:
                return None, True  # No changes, but ETag matches
            
            # Update in database
            result = self.collection.update_one(
                {
                    "_id": ObjectId(progress_id),
                    "userId": ObjectId(user_id)
                },
                {"$set": update_doc}
            )
            
            if result.modified_count == 0:
                return None, True  # No changes made, but ETag matches
            
            # Retrieve updated progress
            updated_progress = self.collection.find_one({"_id": ObjectId(progress_id)})
            logger.info(f"Updated watch progress with ID: {progress_id}")
            
            return ContinueWatchingModel.serialize_watch_progress(updated_progress), True
        except Exception as e:
            logger.error(f"Error updating watch progress {progress_id}: {e}")
            raise

    def mark_as_completed(self, content_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Mark content as completed"""
        try:
            if not validate_object_id(user_id) or not validate_object_id(content_id):
                return None
            
            update_data = {
                "completed": True,
                "progressPercentage": 100,
                "currentTime": 0  # Reset for potential re-watching
            }
            
            result = self.collection.update_one(
                {
                    "userId": ObjectId(user_id),
                    "contentId": ObjectId(content_id),
                    "isActive": True
                },
                {
                    "$set": {
                        **update_data,
                        "updatedAt": datetime.utcnow(),
                        "updatedBy": ObjectId(user_id),
                        "lastWatchedAt": datetime.utcnow()
                    }
                }
            )
            
            if result.modified_count > 0:
                updated_progress = self.collection.find_one({
                    "userId": ObjectId(user_id),
                    "contentId": ObjectId(content_id)
                })
                logger.info(f"Marked content {content_id} as completed for user {user_id}")
                return ContinueWatchingModel.serialize_watch_progress(updated_progress)
            
            return None
        except Exception as e:
            logger.error(f"Error marking content as completed: {e}")
            raise

    def reset_progress(self, content_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Reset watch progress for content"""
        try:
            if not validate_object_id(user_id) or not validate_object_id(content_id):
                return None
            
            update_data = {
                "currentTime": 0,
                "progressPercentage": 0,
                "completed": False
            }
            
            result = self.collection.update_one(
                {
                    "userId": ObjectId(user_id),
                    "contentId": ObjectId(content_id),
                    "isActive": True
                },
                {
                    "$set": {
                        **update_data,
                        "updatedAt": datetime.utcnow(),
                        "updatedBy": ObjectId(user_id),
                        "lastWatchedAt": datetime.utcnow()
                    }
                }
            )
            
            if result.modified_count > 0:
                updated_progress = self.collection.find_one({
                    "userId": ObjectId(user_id),
                    "contentId": ObjectId(content_id)
                })
                logger.info(f"Reset progress for content {content_id} for user {user_id}")
                return ContinueWatchingModel.serialize_watch_progress(updated_progress)
            
            return None
        except Exception as e:
            logger.error(f"Error resetting progress: {e}")
            raise

    def get_recently_completed(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recently completed content"""
        try:
            if not validate_object_id(user_id):
                return []
            
            cursor = self.collection.find({
                "userId": ObjectId(user_id),
                "completed": True,
                "isActive": True
            }).sort("lastWatchedAt", -1).limit(limit)
            
            completed_items = list(cursor)
            return ContinueWatchingModel.serialize_watch_progress_list(completed_items)
        except Exception as e:
            logger.error(f"Error retrieving recently completed for user {user_id}: {e}")
            raise

    def get_watch_statistics(self, user_id: str) -> Dict[str, Any]:
        """Get watch statistics for a user"""
        try:
            if not validate_object_id(user_id):
                return {}
            
            # Total watch time (in seconds)
            total_watch_time_result = list(self.collection.aggregate([
                {"$match": {"userId": ObjectId(user_id), "isActive": True}},
                {"$group": {"_id": None, "totalWatchTime": {"$sum": "$currentTime"}}}
            ]))
            
            total_watch_time = total_watch_time_result[0]["totalWatchTime"] if total_watch_time_result else 0
            
            # Content statistics
            total_content = self.collection.count_documents({
                "userId": ObjectId(user_id),
                "isActive": True
            })
            
            completed_content = self.collection.count_documents({
                "userId": ObjectId(user_id),
                "completed": True,
                "isActive": True
            })
            
            # Recent activity (last 7 days)
            week_ago = datetime.utcnow() - timedelta(days=7)
            recent_activity = self.collection.count_documents({
                "userId": ObjectId(user_id),
                "isActive": True,
                "lastWatchedAt": {"$gte": week_ago}
            })
            
            # Most watched courses
            course_stats = list(self.collection.aggregate([
                {"$match": {"userId": ObjectId(user_id), "isActive": True}},
                {"$group": {"_id": "$courseId", "watchCount": {"$sum": 1}, "totalTime": {"$sum": "$currentTime"}}},
                {"$sort": {"watchCount": -1}},
                {"$limit": 5}
            ]))
            
            return {
                "totalWatchTime": total_watch_time,
                "totalContent": total_content,
                "completedContent": completed_content,
                "completionRate": (completed_content / total_content * 100) if total_content > 0 else 0,
                "recentActivity7Days": recent_activity,
                "topCourses": [
                    {
                        "courseId": str(stat["_id"]),
                        "watchCount": stat["watchCount"],
                        "totalTime": stat["totalTime"]
                    } for stat in course_stats
                ]
            }
        except Exception as e:
            logger.error(f"Error getting watch statistics for user {user_id}: {e}")
            raise

    def cleanup_old_progress(self, user_id: str, days_old: int = 90) -> int:
        """Clean up watch progress older than specified days (soft delete)"""
        try:
            if not validate_object_id(user_id):
                return 0
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_old)
            
            result = self.collection.update_many(
                {
                    "userId": ObjectId(user_id),
                    "lastWatchedAt": {"$lt": cutoff_date},
                    "isActive": True
                },
                {
                    "$set": {
                        "isActive": False,
                        "updatedAt": datetime.utcnow(),
                        "updatedBy": ObjectId(user_id)
                    }
                }
            )
            
            cleaned_count = result.modified_count
            if cleaned_count > 0:
                logger.info(f"Cleaned up {cleaned_count} old watch progress records for user {user_id}")
            
            return cleaned_count
        except Exception as e:
            logger.error(f"Error cleaning up old progress for user {user_id}: {e}")
            raise

    # Device-related methods
    def get_watch_progress_by_device(self, user_id: str, device_type: str = None, 
                                   platform: str = None, limit: int = 20) -> List[Dict[str, Any]]:
        """Get watch progress filtered by device information"""
        try:
            if not validate_object_id(user_id):
                return []
            
            query = {"userId": ObjectId(user_id), "isActive": True}
            
            # Add device filters if provided
            device_filters = {}
            if device_type:
                device_filters["deviceInfo.deviceType"] = device_type
            if platform:
                device_filters["deviceInfo.platform"] = platform
            
            if device_filters:
                query.update(device_filters)
            
            cursor = self.collection.find(query).sort("lastWatchedAt", -1).limit(limit)
            progress_items = list(cursor)
            
            logger.info(f"Retrieved {len(progress_items)} progress items for user {user_id} with device filters")
            return ContinueWatchingModel.serialize_watch_progress_list(progress_items)
        except Exception as e:
            logger.error(f"Error retrieving progress by device: {e}")
            raise

    def get_device_statistics(self, user_id: str) -> Dict[str, Any]:
        """Get device usage statistics for a user"""
        try:
            if not validate_object_id(user_id):
                return {}
            
            # Device type distribution
            device_stats = list(self.collection.aggregate([
                {"$match": {"userId": ObjectId(user_id), "isActive": True}},
                {"$group": {
                    "_id": "$deviceInfo.deviceType",
                    "count": {"$sum": 1},
                    "totalWatchTime": {"$sum": "$currentTime"},
                    "lastWatched": {"$max": "$lastWatchedAt"}
                }},
                {"$sort": {"count": -1}}
            ]))
            
            # Platform distribution
            platform_stats = list(self.collection.aggregate([
                {"$match": {"userId": ObjectId(user_id), "isActive": True}},
                {"$group": {
                    "_id": "$deviceInfo.platform",
                    "count": {"$sum": 1}
                }},
                {"$sort": {"count": -1}}
            ]))
            
            # Browser distribution
            browser_stats = list(self.collection.aggregate([
                {"$match": {"userId": ObjectId(user_id), "isActive": True}},
                {"$group": {
                    "_id": "$deviceInfo.browser",
                    "count": {"$sum": 1}
                }},
                {"$sort": {"count": -1}}
            ]))
            
            # Most recent devices
            recent_devices = list(self.collection.find(
                {"userId": ObjectId(user_id), "isActive": True}
            ).sort("lastWatchedAt", -1).limit(5))
            
            return {
                "deviceTypes": [
                    {
                        "deviceType": stat["_id"] or "Unknown",
                        "count": stat["count"],
                        "totalWatchTime": stat["totalWatchTime"],
                        "lastWatched": stat["lastWatched"].isoformat() if stat["lastWatched"] else None
                    } for stat in device_stats
                ],
                "platforms": [
                    {
                        "platform": stat["_id"] or "Unknown", 
                        "count": stat["count"]
                    } for stat in platform_stats
                ],
                "browsers": [
                    {
                        "browser": stat["_id"] or "Unknown",
                        "count": stat["count"]
                    } for stat in browser_stats
                ],
                "recentDevices": ContinueWatchingModel.serialize_watch_progress_list(recent_devices)
            }
        except Exception as e:
            logger.error(f"Error getting device statistics for user {user_id}: {e}")
            raise

    def get_popular_devices_across_platform(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most popular devices across all users (admin only)"""
        try:
            device_stats = list(self.collection.aggregate([
                {"$match": {"isActive": True}},
                {"$group": {
                    "_id": {
                        "deviceType": "$deviceInfo.deviceType",
                        "platform": "$deviceInfo.platform",
                        "browser": "$deviceInfo.browser"
                    },
                    "userCount": {"$addToSet": "$userId"},
                    "totalSessions": {"$sum": 1},
                    "totalWatchTime": {"$sum": "$currentTime"}
                }},
                {"$project": {
                    "deviceType": "$_id.deviceType",
                    "platform": "$_id.platform", 
                    "browser": "$_id.browser",
                    "userCount": {"$size": "$userCount"},
                    "totalSessions": 1,
                    "totalWatchTime": 1
                }},
                {"$sort": {"userCount": -1, "totalSessions": -1}},
                {"$limit": limit}
            ]))
            
            return device_stats
        except Exception as e:
            logger.error(f"Error getting popular devices: {e}")
            raise

    def migrate_progress_to_new_device(self, user_id: str, old_device_info: Dict[str, Any], 
                                     new_device_info: Dict[str, Any]) -> Dict[str, Any]:
        """Migrate progress from one device to another"""
        try:
            if not validate_object_id(user_id):
                return {"migrated": 0, "errors": []}
            
            # Find progress items from old device
            old_device_query = {"userId": ObjectId(user_id), "isActive": True}
            if old_device_info.get("deviceType"):
                old_device_query["deviceInfo.deviceType"] = old_device_info["deviceType"]
            if old_device_info.get("platform"):
                old_device_query["deviceInfo.platform"] = old_device_info["platform"]
            
            progress_items = list(self.collection.find(old_device_query))
            
            migrated_count = 0
            errors = []
            
            for item in progress_items:
                try:
                    # Update device info while keeping progress data
                    result = self.collection.update_one(
                        {"_id": item["_id"]},
                        {"$set": {
                            "deviceInfo": new_device_info,
                            "updatedAt": datetime.utcnow(),
                            "updatedBy": ObjectId(user_id)
                        }}
                    )
                    
                    if result.modified_count > 0:
                        migrated_count += 1
                        
                except Exception as e:
                    errors.append(f"Failed to migrate item {item['_id']}: {str(e)}")
            
            logger.info(f"Migrated {migrated_count} progress items for user {user_id}")
            return {
                "migrated": migrated_count,
                "total": len(progress_items),
                "errors": errors
            }
        except Exception as e:
            logger.error(f"Error migrating progress to new device: {e}")
            raise

    # Admin methods
    def get_all_continue_watching(self, limit: int = 100, skip: int = 0) -> List[Dict[str, Any]]:
        """Get all continue watching items (admin only)"""
        try:
            cursor = self.collection.find({"isActive": True}) \
                .sort("lastWatchedAt", -1) \
                .skip(skip) \
                .limit(limit)
            
            progress_items = list(cursor)
            logger.info(f"Retrieved {len(progress_items)} continue watching items for admin")
            return ContinueWatchingModel.serialize_watch_progress_list(progress_items)
        except Exception as e:
            logger.error(f"Error retrieving all continue watching: {e}")
            raise

    def get_continue_watching_by_course(self, course_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get continue watching items for a specific course (admin only)"""
        try:
            if not validate_object_id(course_id):
                return []
            
            cursor = self.collection.find({
                "courseId": ObjectId(course_id),
                "isActive": True
            }).sort("lastWatchedAt", -1).limit(limit)
            
            progress_items = list(cursor)
            return ContinueWatchingModel.serialize_watch_progress_list(progress_items)
        except Exception as e:
            logger.error(f"Error retrieving continue watching for course {course_id}: {e}")
            raise

    def get_recent_activity(self, hours: int = 24, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent watch activity across all users (admin only)"""
        try:
            time_threshold = datetime.utcnow() - timedelta(hours=hours)
            
            cursor = self.collection.find({
                "lastWatchedAt": {"$gte": time_threshold},
                "isActive": True
            }).sort("lastWatchedAt", -1).limit(limit)
            
            activity_items = list(cursor)
            return ContinueWatchingModel.serialize_watch_progress_list(activity_items)
        except Exception as e:
            logger.error(f"Error retrieving recent activity: {e}")
            raise

    def bulk_update_progress(self, updates: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Bulk update watch progress (admin only)"""
        try:
            results = {
                "processed": 0,
                "updated": 0,
                "errors": []
            }
            
            for update_data in updates:
                try:
                    if not all(key in update_data for key in ["userId", "contentId"]):
                        results["errors"].append(f"Missing required fields in update: {update_data}")
                        continue
                    
                    user_id = update_data["userId"]
                    content_id = update_data["contentId"]
                    
                    if not validate_object_id(user_id) or not validate_object_id(content_id):
                        results["errors"].append(f"Invalid ID format in: {update_data}")
                        continue
                    
                    # Use upsert to create or update
                    progress_data = {
                        "userId": user_id,
                        "contentId": content_id,
                        "courseId": update_data.get("courseId", ""),
                        "sectionId": update_data.get("sectionId", ""),
                        "currentTime": update_data.get("currentTime", 0),
                        "duration": update_data.get("duration", 0),
                        "progressPercentage": update_data.get("progressPercentage", 0),
                        "completed": update_data.get("completed", False)
                    }
                    
                    self.upsert_watch_progress(progress_data, user_id)
                    results["updated"] += 1
                    
                except Exception as e:
                    results["errors"].append(f"Error processing {update_data}: {str(e)}")
                
                results["processed"] += 1
            
            logger.info(f"Bulk update processed: {results}")
            return results
        except Exception as e:
            logger.error(f"Error in bulk update: {e}")
            raise