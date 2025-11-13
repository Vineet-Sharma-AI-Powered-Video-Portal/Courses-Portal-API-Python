from fastapi import APIRouter, HTTPException, Depends, Query, Header, Response
from typing import List, Dict, Any, Optional

from db.conn import get_database
from services.course_content_service import CourseContentService
from auth.config import get_optional_user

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
    current_user: dict = Depends(get_optional_user)
):
    return service.get_all_contents(skip=skip, limit=limit)

@router.get("/course-contents/{content_id}", response_model=Dict[str, Any])
async def get_course_content(
    content_id: str,
    response: Response,
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    content, etag = service.get_content_with_etag(content_id)
    if not content:
        raise HTTPException(status_code=404, detail="Course content not found")
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return content

@router.head("/course-contents/{content_id}")
async def head_course_content(
    content_id: str,
    response: Response,
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    """HEAD request to get course content metadata including ETag"""
    content, etag = service.get_content_with_etag(content_id)
    if not content:
        raise HTTPException(status_code=404, detail="Course content not found")
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return Response(headers=dict(response.headers))

@router.post("/course-contents", response_model=Dict[str, Any])
async def create_course_content(
    content_data: Dict[str, Any],
    response: Response,
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    try:
        content = service.create_content(content_data)
        
        # Generate and add ETag for the newly created resource
        content_with_etag, etag = service.get_content_with_etag(str(content["_id"]))
        if etag:
            response.headers["ETag"] = etag
            response.headers["Location"] = f"/api/v1/course-contents/{content['_id']}"
            response.status_code = 201  # Created
        
        return content
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/course-contents/{content_id}", response_model=Dict[str, Any])
async def update_course_content(
    content_id: str,
    content_data: Dict[str, Any],
    response: Response,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    try:
        if if_match:
            # Atomic update with ETag verification
            updated_content = service.atomic_update_content(content_id, content_data, if_match)
            if not updated_content:
                raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
        else:
            # Regular update without ETag verification
            updated_content, _ = service.update_content(content_id, content_data)
        
        if not updated_content:
            raise HTTPException(status_code=404, detail="Course content not found")
        
        # Generate new ETag for updated resource
        _, new_etag = service.get_content_with_etag(content_id)
        if new_etag:
            response.headers["ETag"] = new_etag
        
        return updated_content
        
    except ValueError as e:
        if "ETag mismatch" in str(e):
            raise HTTPException(status_code=412, detail="Precondition Failed - Resource has been modified")
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/course-contents/{content_id}")
async def delete_course_content(
    content_id: str,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    deleted, etag_match = service.delete_content(content_id, if_match)
    
    if not etag_match:
        raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Course content not found")
    
    return {"message": "Course content deleted successfully"}