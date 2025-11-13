from fastapi import APIRouter, HTTPException, Depends, Query, Header, Response
from typing import List, Dict, Any, Optional

from db.conn import get_database
from services.course_service import CourseService
from auth.config import get_optional_user
from utils.etag import generate_etag, verify_if_none_match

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
    current_user: dict = Depends(get_optional_user)
):
    courses = service.get_all_courses(skip=skip, limit=limit)
    return courses

@router.get("/courses/{course_id}", response_model=Dict[str, Any])
async def get_course(
    course_id: str,
    response: Response,
    if_none_match: Optional[str] = Header(None, alias="If-None-Match"),
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_optional_user)
):
    course, etag = service.get_course_with_etag(course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    # Check If-None-Match for conditional GET
    if if_none_match and verify_if_none_match(course, if_none_match):
        response.status_code = 304  # Not Modified
        return Response(content=None, status_code=304)
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return course

@router.head("/courses/{course_id}")
async def head_course(
    course_id: str,
    response: Response,
    if_none_match: Optional[str] = Header(None, alias="If-None-Match"),
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_optional_user)
):
    """HEAD request to get course metadata including ETag"""
    course, etag = service.get_course_with_etag(course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    # Check If-None-Match for conditional HEAD
    if if_none_match and verify_if_none_match(course, if_none_match):
        response.status_code = 304  # Not Modified
        return Response(content=None, status_code=304)
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return Response(headers=dict(response.headers))

# ... rest of the courses router remains the same

@router.post("/courses", response_model=Dict[str, Any])
async def create_course(
    course_data: Dict[str, Any],
    response: Response,
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_optional_user)
):
    try:
        course = service.create_course(course_data)
        
        # Generate and add ETag for the newly created resource
        course_with_etag, etag = service.get_course_with_etag(str(course["_id"]))
        if etag:
            response.headers["ETag"] = etag
            response.headers["Location"] = f"/api/v1/courses/{course['_id']}"
            response.status_code = 201  # Created
        
        return course
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/courses/{course_id}", response_model=Dict[str, Any])
async def update_course(
    course_id: str,
    course_data: Dict[str, Any],
    response: Response,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_optional_user)
):
    try:
        if if_match:
            # Atomic update with ETag verification
            updated_course = service.atomic_update_course(course_id, course_data, if_match)
            if not updated_course:
                raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
        else:
            # Regular update without ETag verification
            updated_course, _ = service.update_course(course_id, course_data)
        
        if not updated_course:
            raise HTTPException(status_code=404, detail="Course not found")
        
        # Generate new ETag for updated resource
        _, new_etag = service.get_course_with_etag(course_id)
        if new_etag:
            response.headers["ETag"] = new_etag
        
        return updated_course
        
    except ValueError as e:
        if "ETag mismatch" in str(e):
            raise HTTPException(status_code=412, detail="Precondition Failed - Resource has been modified")
        raise HTTPException(status_code=400, detail=str(e))

@router.patch("/courses/{course_id}", response_model=Dict[str, Any])
async def partial_update_course(
    course_id: str,
    course_data: Dict[str, Any],
    response: Response,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_optional_user)
):
    try:
        if if_match:
            # Atomic update with ETag verification
            updated_course = service.atomic_update_course(course_id, course_data, if_match)
            if not updated_course:
                raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
        else:
            # Regular update without ETag verification
            updated_course, _ = service.update_course(course_id, course_data)
        
        if not updated_course:
            raise HTTPException(status_code=404, detail="Course not found")
        
        # Generate new ETag for updated resource
        _, new_etag = service.get_course_with_etag(course_id)
        if new_etag:
            response.headers["ETag"] = new_etag
        
        return updated_course
        
    except ValueError as e:
        if "ETag mismatch" in str(e):
            raise HTTPException(status_code=412, detail="Precondition Failed - Resource has been modified")
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/courses/{course_id}")
async def delete_course(
    course_id: str,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_optional_user)
):
    deleted, etag_match = service.delete_course(course_id, if_match)
    
    if not etag_match:
        raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Course not found")
    
    return {"message": "Course deleted successfully"}

@router.get("/courses/search/{query}", response_model=List[Dict[str, Any]])
async def search_courses(
    query: str,
    service: CourseService = Depends(get_course_service),
    current_user: dict = Depends(get_optional_user)
):
    return service.search_courses(query)