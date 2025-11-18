from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from auth.dependencies import get_auth_service, get_current_admin_user
from services.course_service import CourseService
from db.conn import get_database

router = APIRouter()

def get_course_service():
    db = get_database()
    collection = db["courses"]
    return CourseService(collection)

class RoleUpdatePayload(BaseModel):
    roles: List[str] = Field(..., min_length=1, description="List of roles to assign")


@router.delete("/admin/courses/{course_id}")
async def admin_delete_course(
    course_id: str,
    service: CourseService = Depends(get_course_service),
    _admin_user: dict = Depends(get_current_admin_user)
):
    """Admin-only endpoint to delete courses"""
    deleted = service.delete_course(course_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Course not found")
    return {"message": "Course deleted by admin"}

@router.get("/admin/users", response_model=List[Dict[str, Any]])
async def get_all_users(
    limit: int = Query(100, ge=1, le=500),
    skip: int = Query(0, ge=0),
    auth_service = Depends(get_auth_service),
    _admin_user: dict = Depends(get_current_admin_user),
):
    """Admin-only endpoint to get all users"""
    return auth_service.list_users(limit=limit, skip=skip)


@router.get("/admin/users/{user_id}", response_model=Dict[str, Any])
async def get_user_details(
    user_id: str,
    auth_service = Depends(get_auth_service),
    _admin_user: dict = Depends(get_current_admin_user),
):
    """Retrieve user details including roles."""
    user = auth_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.put("/admin/users/{user_id}/roles", response_model=Dict[str, Any])
async def replace_user_roles(
    user_id: str,
    payload: RoleUpdatePayload,
    auth_service = Depends(get_auth_service),
    admin_user: dict = Depends(get_current_admin_user),
):
    """Replace the roles on a user."""
    updated_user = auth_service.update_user_roles(
        user_id,
        payload.roles,
        updated_by=admin_user.get("_id"),
    )
    if not updated_user:
        raise HTTPException(status_code=404, detail="User not found or invalid user ID")
    return updated_user


@router.post("/admin/users/{user_id}/roles/{role}", response_model=Dict[str, Any])
async def add_user_role(
    user_id: str,
    role: str,
    auth_service = Depends(get_auth_service),
    admin_user: dict = Depends(get_current_admin_user),
):
    """Add a single role to a user."""
    try:
        updated_user = auth_service.add_role_to_user(
            user_id,
            role,
            updated_by=admin_user.get("_id"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not updated_user:
        raise HTTPException(status_code=404, detail="User not found or invalid user ID")
    return updated_user


@router.delete("/admin/users/{user_id}/roles/{role}", response_model=Dict[str, Any])
async def remove_user_role(
    user_id: str,
    role: str,
    auth_service = Depends(get_auth_service),
    admin_user: dict = Depends(get_current_admin_user),
):
    """Remove a role from a user."""
    try:
        updated_user = auth_service.remove_role_from_user(
            user_id,
            role,
            updated_by=admin_user.get("_id"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not updated_user:
        raise HTTPException(status_code=404, detail="User not found or invalid user ID")
    return updated_user