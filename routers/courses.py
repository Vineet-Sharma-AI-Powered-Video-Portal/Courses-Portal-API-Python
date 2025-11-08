from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Dict, Any

from db.conn import get_database
from services.course_service import CourseService
from auth.dependencies import get_current_active_user

router = APIRouter()

def get_course_service():
    db = get_database()
    collection = db["course"]
    return CourseService(collection)

@router.get("/courses", response_model=List[Dict[str, Any]])
async def get_courses(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_current_active_user)
):
    return service.get_all_courses(skip=skip, limit=limit)

@router.get("/courses/{course_id}", response_model=Dict[str, Any])
async def get_course(
    course_id: str,
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_current_active_user)
):
    course = service.get_course_by_id(course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course

@router.post("/courses", response_model=Dict[str, Any])
async def create_course(
    course_data: Dict[str, Any],
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_current_active_user)
):
    try:
        return service.create_course(course_data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/courses/{course_id}", response_model=Dict[str, Any])
async def update_course(
    course_id: str,
    course_data: Dict[str, Any],
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_current_active_user)
):
    updated_course = service.update_course(course_id, course_data)
    if not updated_course:
        raise HTTPException(status_code=404, detail="Course not found")
    return updated_course

@router.delete("/courses/{course_id}")
async def delete_course(
    course_id: str,
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_current_active_user)
):
    deleted = service.delete_course(course_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Course not found")
    return {"message": "Course deleted successfully"}

@router.get("/courses/search/{query}", response_model=List[Dict[str, Any]])
async def search_courses(
    query: str,
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_current_active_user)
):
    return service.search_courses(query)