from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Dict, Any

from db.conn import get_database
from services.course_content_service import CourseContentService
from auth.dependencies import get_current_active_user

router = APIRouter()

def get_course_content_service():
    db = get_database()
    collection = db["courseContent"]
    return CourseContentService(collection)

@router.get("/course-contents", response_model=List[Dict[str, Any]])
async def get_course_contents(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_current_active_user)
):
    return service.get_all_contents(skip=skip, limit=limit)

@router.get("/course-contents/{content_id}", response_model=Dict[str, Any])
async def get_course_content(
    content_id: str,
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_current_active_user)
):
    content = service.get_content_by_id(content_id)
    if not content:
        raise HTTPException(status_code=404, detail="Course content not found")
    return content

@router.get("/courses/{course_id}/contents", response_model=List[Dict[str, Any]])
async def get_contents_by_course(
    course_id: str,
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_current_active_user)
):
    return service.get_contents_by_course(course_id)

@router.post("/course-contents", response_model=Dict[str, Any])
async def create_course_content(
    content_data: Dict[str, Any],
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_current_active_user)
):
    try:
        return service.create_content(content_data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/course-contents/{content_id}", response_model=Dict[str, Any])
async def update_course_content(
    content_id: str,
    content_data: Dict[str, Any],
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_current_active_user)
):
    updated_content = service.update_content(content_id, content_data)
    if not updated_content:
        raise HTTPException(status_code=404, detail="Course content not found")
    return updated_content

@router.delete("/course-contents/{content_id}")
async def delete_course_content(
    content_id: str,
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_current_active_user)
):
    deleted = service.delete_content(content_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Course content not found")
    return {"message": "Course content deleted successfully"}