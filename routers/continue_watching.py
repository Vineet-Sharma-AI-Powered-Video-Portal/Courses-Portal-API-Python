from fastapi import APIRouter, HTTPException, Depends, Query, Header, Response, Request
from typing import List, Dict, Any, Optional
import logging

from db.conn import get_database
from services.continue_watching_service import ContinueWatchingService
from auth.dependencies import require_roles
from auth.roles import user_has_role
from utils.validation import validate_object_id

logger = logging.getLogger(__name__)

router = APIRouter()

learner_access = require_roles(["learner"])
admin_access = require_roles(["admin"], allow_admin_override=False)

def get_continue_watching_service():
    db = get_database()
    collection = db["continueWatching"]
    return ContinueWatchingService(collection)

@router.get("/continue-watching", response_model=List[Dict[str, Any]])
async def get_continue_watching(
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    limit: int = Query(20, ge=1, le=50, description="Number of items to return"),
    include_completed: bool = Query(False, description="Include completed content"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get continue watching items for a user"""
    try:
        # If user_id is provided and current user is admin, use provided user_id
        # Otherwise, use current user's ID
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        return service.get_user_continue_watching(
            user_id=target_user_id,
            limit=limit,
            include_completed=include_completed
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving continue watching: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/continue-watching/user/{user_id}", response_model=List[Dict[str, Any]])
async def get_continue_watching_by_user(
    user_id: str,
    limit: int = Query(20, ge=1, le=50, description="Number of items to return"),
    include_completed: bool = Query(False, description="Include completed content"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get continue watching items for a specific user (admin only)"""
    try:
        # Check if current user is admin or requesting their own data
        if user_id != current_user["_id"] and not user_has_role(current_user, "admin"):
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        
        if not validate_object_id(user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        return service.get_user_continue_watching(
            user_id=user_id,
            limit=limit,
            include_completed=include_completed
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving continue watching for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/continue-watching/content/{content_id}", response_model=Dict[str, Any])
async def get_content_progress(
    content_id: str,
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get watch progress for specific content"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id) or not validate_object_id(content_id):
            raise HTTPException(status_code=400, detail="Invalid ID format")
        
        progress = service.get_watch_progress_by_content(target_user_id, content_id)
        
        if not progress:
            raise HTTPException(status_code=404, detail="No watch progress found for this content")
        
        return progress
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving content progress: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/users/{user_id}/continue-watching/content/{content_id}", response_model=Dict[str, Any])
async def get_user_content_progress(
    user_id: str,
    content_id: str,
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get watch progress for specific content of a user (admin only)"""
    try:
        # Check if current user is admin or requesting their own data
        if user_id != current_user["_id"] and not user_has_role(current_user, "admin"):
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        
        if not validate_object_id(user_id) or not validate_object_id(content_id):
            raise HTTPException(status_code=400, detail="Invalid ID format")
        
        progress = service.get_watch_progress_by_content(user_id, content_id)
        
        if not progress:
            raise HTTPException(status_code=404, detail="No watch progress found for this content")
        
        return progress
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving user content progress: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/continue-watching", response_model=Dict[str, Any])
async def upsert_watch_progress(
    progress_data: Dict[str, Any],
    request: Request,
    response: Response,
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Create or update watch progress"""
    try:
        # Determine target user ID
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        # Override userId in progress_data with target user ID
        progress_data["userId"] = target_user_id
        
        # Automatically capture device information if not provided
        if "deviceInfo" not in progress_data:
            try:
                from utils.device_detection import DeviceDetection
                progress_data["deviceInfo"] = DeviceDetection.detect_device_info(request)
            except ImportError:
                # Fallback if device detection is not available
                progress_data["deviceInfo"] = {
                    "platform": "Unknown",
                    "browser": "Unknown",
                    "deviceType": "Unknown",
                    "userAgent": request.headers.get("user-agent", ""),
                    "ipAddress": request.client.host if request.client else "unknown",
                    "isMobile": False,
                    "isTablet": False,
                    "isDesktop": True
                }
        
        progress = service.upsert_watch_progress(progress_data, target_user_id)
        
        # Generate and add ETag for the resource
        progress_with_etag, etag = service.get_watch_progress_with_etag(progress["_id"], target_user_id)
        if etag:
            response.headers["ETag"] = etag
            response.headers["Location"] = f"/api/v1/continue-watching/{progress['_id']}"
            response.status_code = 200
        
        return progress
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error upserting watch progress: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/users/{user_id}/continue-watching", response_model=Dict[str, Any])
async def upsert_watch_progress_for_user(
    user_id: str,
    progress_data: Dict[str, Any],
    response: Response,
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Create or update watch progress for a specific user (admin only)"""
    try:
        if not validate_object_id(user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        # Override userId in progress_data with target user ID
        progress_data["userId"] = user_id
        
        progress = service.upsert_watch_progress(progress_data, user_id)
        
        # Generate and add ETag for the resource
        progress_with_etag, etag = service.get_watch_progress_with_etag(progress["_id"], user_id)
        if etag:
            response.headers["ETag"] = etag
            response.headers["Location"] = f"/api/v1/continue-watching/{progress['_id']}"
            response.status_code = 200
        
        return progress
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error upserting watch progress for user {user_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.put("/continue-watching/{progress_id}", response_model=Dict[str, Any])
async def update_watch_progress(
    progress_id: str,
    progress_data: Dict[str, Any],
    response: Response,
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Update watch progress"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(progress_id) or not validate_object_id(target_user_id):
            raise HTTPException(status_code=400, detail="Invalid ID format")
        
        updated_progress, etag_match = service.update_watch_progress(
            progress_id, progress_data, target_user_id, if_match
        )
        
        if not etag_match:
            raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
        
        if not updated_progress:
            raise HTTPException(status_code=404, detail="Watch progress not found")
        
        # Generate new ETag for updated resource
        _, new_etag = service.get_watch_progress_with_etag(progress_id, target_user_id)
        if new_etag:
            response.headers["ETag"] = new_etag
        
        return updated_progress
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error updating watch progress: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/continue-watching/content/{content_id}/complete")
async def mark_content_completed(
    content_id: str,
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Mark content as completed"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id) or not validate_object_id(content_id):
            raise HTTPException(status_code=400, detail="Invalid ID format")
        
        progress = service.mark_as_completed(content_id, target_user_id)
        
        if not progress:
            raise HTTPException(status_code=404, detail="Watch progress not found for this content")
        
        return {"message": "Content marked as completed", "progress": progress}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error marking content as completed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/users/{user_id}/continue-watching/content/{content_id}/complete")
async def mark_user_content_completed(
    user_id: str,
    content_id: str,
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Mark content as completed for a specific user (admin only)"""
    try:
        if not validate_object_id(user_id) or not validate_object_id(content_id):
            raise HTTPException(status_code=400, detail="Invalid ID format")
        
        progress = service.mark_as_completed(content_id, user_id)
        
        if not progress:
            raise HTTPException(status_code=404, detail="Watch progress not found for this content")
        
        return {"message": "Content marked as completed", "progress": progress}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error marking user content as completed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/continue-watching/content/{content_id}/reset")
async def reset_content_progress(
    content_id: str,
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Reset watch progress for content"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id) or not validate_object_id(content_id):
            raise HTTPException(status_code=400, detail="Invalid ID format")
        
        progress = service.reset_progress(content_id, target_user_id)
        
        if not progress:
            raise HTTPException(status_code=404, detail="Watch progress not found for this content")
        
        return {"message": "Progress reset successfully", "progress": progress}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resetting content progress: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/continue-watching/completed", response_model=List[Dict[str, Any]])
async def get_recently_completed(
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    limit: int = Query(10, ge=1, le=50),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get recently completed content"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        return service.get_recently_completed(target_user_id, limit)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving recently completed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/continue-watching/stats", response_model=Dict[str, Any])
async def get_watch_statistics(
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get watch statistics for a user"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        stats = service.get_watch_statistics(target_user_id)
        return stats
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving watch statistics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/users/{user_id}/continue-watching/stats", response_model=Dict[str, Any])
async def get_user_watch_statistics(
    user_id: str,
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Get watch statistics for a specific user (admin only)"""
    try:
        if not validate_object_id(user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        stats = service.get_watch_statistics(user_id)
        return stats
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving user watch statistics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/continue-watching/cleanup")
async def cleanup_old_progress(
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    days_old: int = Query(90, ge=30, le=365, description="Clean up progress older than X days"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Clean up old watch progress records"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        cleaned_count = service.cleanup_old_progress(target_user_id, days_old)
        
        return {"message": f"Cleaned up {cleaned_count} old watch progress records"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cleaning up old progress: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Device-related endpoints
@router.get("/continue-watching/device/stats", response_model=Dict[str, Any])
async def get_device_statistics(
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get device usage statistics for a user"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        stats = service.get_device_statistics(target_user_id)
        return stats
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving device statistics: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/continue-watching/device/filter", response_model=List[Dict[str, Any]])
async def get_progress_by_device(
    device_type: Optional[str] = Query(None, description="Filter by device type"),
    platform: Optional[str] = Query(None, description="Filter by platform"),
    user_id: Optional[str] = Query(None, description="User ID (admin only)"),
    limit: int = Query(20, ge=1, le=100),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Get watch progress filtered by device information"""
    try:
        target_user_id = user_id if user_id and user_has_role(current_user, "admin") else current_user["_id"]
        
        if not validate_object_id(target_user_id):
            raise HTTPException(status_code=400, detail="Invalid user ID format")
        
        return service.get_watch_progress_by_device(
            user_id=target_user_id,
            device_type=device_type,
            platform=platform,
            limit=limit
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving progress by device: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/continue-watching/device/migrate")
async def migrate_device_progress(
    migration_data: Dict[str, Any],
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(learner_access)
):
    """Migrate progress from one device to another"""
    try:
        user_id = current_user["_id"]
        
        old_device_info = migration_data.get("oldDeviceInfo", {})
        new_device_info = migration_data.get("newDeviceInfo", {})
        
        if not old_device_info or not new_device_info:
            raise HTTPException(status_code=400, detail="Both old and new device info are required")
        
        result = service.migrate_progress_to_new_device(user_id, old_device_info, new_device_info)
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error migrating device progress: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Admin-only endpoints
@router.get("/admin/continue-watching", response_model=List[Dict[str, Any]])
async def get_all_continue_watching(
    limit: int = Query(100, ge=1, le=1000),
    skip: int = Query(0, ge=0),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Get all continue watching items (admin only)"""
    try:
        return service.get_all_continue_watching(limit=limit, skip=skip)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving all continue watching: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/admin/continue-watching/course/{course_id}", response_model=List[Dict[str, Any]])
async def get_continue_watching_by_course(
    course_id: str,
    limit: int = Query(100, ge=1, le=1000),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Get continue watching items for a course (admin only)"""
    try:
        if not validate_object_id(course_id):
            raise HTTPException(status_code=400, detail="Invalid course ID format")
        
        return service.get_continue_watching_by_course(course_id, limit)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving course continue watching: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/admin/continue-watching/activity/recent", response_model=List[Dict[str, Any]])
async def get_recent_activity(
    hours: int = Query(24, ge=1, le=168, description="Hours to look back"),
    limit: int = Query(100, ge=1, le=1000),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Get recent watch activity (admin only)"""
    try:
        return service.get_recent_activity(hours=hours, limit=limit)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving recent activity: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/admin/continue-watching/bulk-update")
async def bulk_update_progress(
    updates: List[Dict[str, Any]],
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Bulk update watch progress (admin only)"""
    try:
        results = service.bulk_update_progress(updates)
        return results
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in bulk update: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/admin/continue-watching/devices/popular", response_model=List[Dict[str, Any]])
async def get_popular_devices(
    limit: int = Query(10, ge=1, le=50),
    service: ContinueWatchingService = Depends(get_continue_watching_service),
    current_user: dict = Depends(admin_access)
):
    """Get most popular devices across platform (admin only)"""
    try:
        return service.get_popular_devices_across_platform(limit=limit)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving popular devices: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")