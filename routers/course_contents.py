from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List

from db.conn import get_database
from services.course_content_service import CourseContentService
from models.course_content import CourseContent, CourseContentCreate, CourseContentUpdate

router = APIRouter()

def get_course_content_service():
    db = get_database()
    collection = db["courseContent"]
    return CourseContentService(collection)

@router.get("/course-contents", response_model=List[CourseContent])
async def get_course_contents(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: CourseContentService = Depends(get_course_content_service)
):
    return await service.get_all_contents(skip=skip, limit=limit)

@router.get("/course-contents/{content_id}", response_model=CourseContent)
async def get_course_content(
    content_id: str,
    service: CourseContentService = Depends(get_course_content_service)
):
    content = await service.get_content_by_id(content_id)
    if not content:
        raise HTTPException(status_code=404, detail="Course content not found")
    return content

@router.get("/courses/{course_id}/contents", response_model=List[CourseContent])
async def get_contents_by_course(
    course_id: str,
    service: CourseContentService = Depends(get_course_content_service)
):
    return await service.get_contents_by_course(course_id)

@router.post("/course-contents", response_model=CourseContent)
async def create_course_content(
    content: CourseContentCreate,
    service: CourseContentService = Depends(get_course_content_service)
):
    return await service.create_content(content)

@router.put("/course-contents/{content_id}", response_model=CourseContent)
async def update_course_content(
    content_id: str,
    content: CourseContentUpdate,
    service: CourseContentService = Depends(get_course_content_service)
):
    updated_content = await service.update_content(content_id, content)
    if not updated_content:
        raise HTTPException(status_code=404, detail="Course content not found")
    return updated_content

@router.delete("/course-contents/{content_id}")
async def delete_course_content(
    content_id: str,
    service: CourseContentService = Depends(get_course_content_service)
):
    deleted = await service.delete_content(content_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Course content not found")
    return {"message": "Course content deleted successfully"}