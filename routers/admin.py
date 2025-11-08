from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Any

from auth.dependencies import get_current_admin_user
from services.course_service import CourseService
from db.conn import get_database

router = APIRouter()

def get_course_service():
    db = get_database()
    collection = db["courses"]
    return CourseService(collection)

@router.delete("/admin/courses/{course_id}")
async def admin_delete_course(
    course_id: str,
    service: CourseService = Depends(get_course_service),
    admin_user: dict = Depends(get_current_admin_user)
):
    """Admin-only endpoint to delete courses"""
    deleted = service.delete_course(course_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Course not found")
    return {"message": "Course deleted by admin"}

@router.get("/admin/users", response_model=List[Dict[str, Any]])
async def get_all_users(
    admin_user: dict = Depends(get_current_admin_user),
    auth_service = Depends(get_auth_service)
):
    """Admin-only endpoint to get all users"""
    # You would need to add a method to get all users in auth_service
    pass