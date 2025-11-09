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
    fields: str = Query(None, description="Comma-separated list of fields to include/exclude. Use '-' to exclude fields"),
    preset: str = Query(None, description="Field preset: minimal, basic, transcript, list, search_results, full"),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    # Determine which fields to return
    field_list = _parse_fields_parameter(fields, preset, service)
    
    return service.get_all_contents(skip=skip, limit=limit, fields=field_list)

@router.get("/course-contents/{content_id}", response_model=Dict[str, Any])
async def get_course_content(
    content_id: str,
    response: Response,
    fields: str = Query(None, description="Comma-separated list of fields to include/exclude"),
    preset: str = Query(None, description="Field preset: minimal, basic, transcript, list, search_results, full"),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    # Determine which fields to return
    field_list = _parse_fields_parameter(fields, preset, service)
    
    content, etag = service.get_content_with_etag(content_id, field_list)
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

@router.get("/courses/{course_id}/contents", response_model=List[Dict[str, Any]])
async def get_contents_by_course(
    course_id: str,
    fields: str = Query(None, description="Comma-separated list of fields to include/exclude"),
    preset: str = Query(None, description="Field preset: minimal, basic, transcript, list, search_results, full"),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    # Determine which fields to return
    field_list = _parse_fields_parameter(fields, preset, service)
    
    return service.get_contents_by_course(course_id, field_list)

@router.get("/course-contents/search/transcript", response_model=List[Dict[str, Any]])
async def search_in_transcript(
    keywords: str = Query(..., description="Comma-separated keywords to search in lessonTranscript"),
    course_id: Optional[str] = Query(None, description="Filter by course ID"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    fields: str = Query(None, description="Comma-separated list of fields to include/exclude"),
    preset: str = Query("search_results", description="Field preset: minimal, basic, transcript, list, search_results, full"),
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
        
        # Determine which fields to return
        field_list = _parse_fields_parameter(fields, preset, service)
        
        results = service.search_in_transcript(
            keywords=keyword_list,
            course_id=course_id,
            skip=skip,
            limit=limit,
            fields=field_list
        )
        
        return results
        
    except Exception as e:
        logger.error(f"Error in transcript search: {e}")
        raise HTTPException(status_code=500, detail="Search failed")

@router.get("/course-contents/search/multi-field", response_model=List[Dict[str, Any]])
async def search_in_multiple_fields(
    query: str = Query(..., description="Search query string"),
    search_fields: str = Query("title,section,lessonDescription,lessonTranscript", 
                              description="Comma-separated fields to search in"),
    return_fields: str = Query(None, description="Comma-separated fields to return in results"),
    course_id: Optional[str] = Query(None, description="Filter by course ID"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    preset: str = Query("search_results", description="Field preset: minimal, basic, transcript, list, search_results, full"),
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
        
        # Parse search fields
        search_field_list = [field.strip() for field in search_fields.split(",") if field.strip()]
        
        if not search_field_list:
            raise HTTPException(status_code=400, detail="At least one search field is required")
        
        # Determine which fields to return
        field_list = _parse_fields_parameter(return_fields, preset, service)
        
        results = service.search_in_multiple_fields(
            query=query.strip(),
            search_fields=search_field_list,
            course_id=course_id,
            skip=skip,
            limit=limit,
            return_fields=field_list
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
    fields: str = Query(None, description="Comma-separated list of fields to include/exclude"),
    preset: str = Query("search_results", description="Field preset: minimal, basic, transcript, list, search_results, full"),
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
        # Determine which fields to return
        field_list = _parse_fields_parameter(fields, preset, service)
        
        results = service.advanced_search(
            search_criteria=search_criteria,
            skip=skip,
            limit=limit,
            fields=field_list
        )
        
        return results
        
    except Exception as e:
        logger.error(f"Error in advanced search: {e}")
        raise HTTPException(status_code=500, detail="Advanced search failed")

@router.get("/course-contents/fields/presets")
async def get_field_presets(
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(get_optional_user)
):
    """
    Get available field presets
    """
    return {
        "presets": list(service.FIELD_PRESETS.keys()),
        "default_fields": ["_id", "title", "section", "courseTitle", "videoFilename", "fileSizeBytes", "lessonCount"]
    }

def _parse_fields_parameter(fields: str, preset: str, service: CourseContentService) -> List[str]:
    """
    Parse fields parameter and preset to determine which fields to return
    """
    # Use preset if provided
    if preset:
        preset_fields = service.get_field_preset(preset)
        if preset_fields is not None:
            return preset_fields
    
    # Parse fields parameter if provided
    if fields:
        return [field.strip() for field in fields.split(",") if field.strip()]
    
    # Return None (all fields) if neither preset nor fields specified
    return None