from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Optional
from bson import ObjectId

from db.conn import get_database
from services.course_service import CourseService
from models.course import Course, CourseCreate, CourseUpdate

router = APIRouter()

def get_course_service():
    db = get_database()
    collection = db["courses"]
    return CourseService(collection)

@router.get("/courses", response_model=List[Course])
async def get_courses(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: CourseService = Depends(get_course_service)
):
    return await service.get_all_courses(skip=skip, limit=limit)

@router.get("/courses/{course_id}", response_model=Course)
async def get_course(
    course_id: str,
    service: CourseService = Depends(get_course_service)
):
    course = await service.get_course_by_id(course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course

@router.post("/courses", response_model=Course)
async def create_course(
    course: CourseCreate,
    service: CourseService = Depends(get_course_service)
):
    return await service.create_course(course)

@router.put("/courses/{course_id}", response_model=Course)
async def update_course(
    course_id: str,
    course: CourseUpdate,
    service: CourseService = Depends(get_course_service)
):
    updated_course = await service.update_course(course_id, course)
    if not updated_course:
        raise HTTPException(status_code=404, detail="Course not found")
    return updated_course

@router.delete("/courses/{course_id}")
async def delete_course(
    course_id: str,
    service: CourseService = Depends(get_course_service)
):
    deleted = await service.delete_course(course_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Course not found")
    return {"message": "Course deleted successfully"}

@router.get("/courses/search/{query}", response_model=List[Course])
async def search_courses(
    query: str,
    service: CourseService = Depends(get_course_service)
):
    return await service.search_courses(query)