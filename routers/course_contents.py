from fastapi import APIRouter, HTTPException, Depends, Query, Header, Response
from typing import List, Dict, Any, Optional

from db.conn import get_database
from services.course_content_service import CourseContentService
from auth.config import get_optional_user

router = APIRouter()
import logging
logger = logging.getLogger(__name__)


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

@router.get("/course-contents/search/transcript", response_model=List[Dict[str, Any]])
async def search_in_transcript(
    keywords: str = Query(..., description="Comma-separated keywords to search in lessonTranscript"),
    course_id: Optional[str] = Query(None, description="Filter by course ID"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    """
    Search for multiple keywords in lessonTranscript field
    - Keywords are comma-separated
    - All keywords must be present in the transcript (AND logic)
    - Case-insensitive partial matches
    """
    try:
        # Split keywords by comma and clean them
        keyword_list = [kw.strip() for kw in keywords.split(",") if kw.strip()]
        
        if not keyword_list:
            raise HTTPException(status_code=400, detail="At least one valid keyword is required")
        
        results = service.search_in_transcript(
            keywords=keyword_list,
            course_id=course_id,
            skip=skip,
            limit=limit
        )
        
        return results
        
    except Exception as e:
        logger.error(f"Error in transcript search: {e}")
        raise HTTPException(status_code=500, detail="Search failed")

@router.get("/course-contents/search/multi-field", response_model=List[Dict[str, Any]])
async def search_in_multiple_fields(
    query: str = Query(..., description="Search query string"),
    fields: str = Query("title,section,lessonDescription,lessonTranscript", 
                       description="Comma-separated fields to search in"),
    course_id: Optional[str] = Query(None, description="Filter by course ID"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    """
    Search for query string in multiple fields
    - Search in specified fields (comma-separated)
    - Case-insensitive partial matches
    - OR logic across fields
    """
    try:
        if not query or not query.strip():
            raise HTTPException(status_code=400, detail="Search query is required")
        
        # Parse fields
        field_list = [field.strip() for field in fields.split(",") if field.strip()]
        
        if not field_list:
            raise HTTPException(status_code=400, detail="At least one search field is required")
        
        results = service.search_in_multiple_fields(
            query=query.strip(),
            fields=field_list,
            course_id=course_id,
            skip=skip,
            limit=limit
        )
        
        return results
        
    except Exception as e:
        logger.error(f"Error in multi-field search: {e}")
        raise HTTPException(status_code=500, detail="Search failed")

@router.post("/course-contents/search/advanced", response_model=List[Dict[str, Any]])
async def advanced_search(
    search_criteria: Dict[str, Any],
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    """
    Advanced search with multiple criteria
    Expected fields in search_criteria:
    - transcript_keywords: string or list of strings
    - course_id: string
    - section: string
    - title: string
    - min_file_size: integer
    - max_file_size: integer
    """
    try:
        results = service.advanced_search(
            search_criteria=search_criteria,
            skip=skip,
            limit=limit
        )
        
        return results
        
    except Exception as e:
        logger.error(f"Error in advanced search: {e}")
        raise HTTPException(status_code=500, detail="Advanced search failed")