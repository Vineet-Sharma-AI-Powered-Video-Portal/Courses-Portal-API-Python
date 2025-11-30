from fastapi import APIRouter, HTTPException, Depends, Query, Header, Response, status
from typing import List, Dict, Any, Optional
import logging

from db.conn import get_database
from services.course_content_service import CourseContentService
from auth.config import get_optional_user
from auth.dependencies import require_roles
from utils.etag import verify_if_none_match

logger = logging.getLogger(__name__)

router = APIRouter()

# Admin access dependency
admin_access = require_roles(["admin"])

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

@router.post("/course-contents", response_model=Dict[str, Any])
async def create_course_content(
    content_data: Dict[str, Any],
    response: Response,
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(admin_access)
):
    """Create a new course content (admin only)"""
    try:
        # Validate required fields for creation
        required_fields = ['courseTitle', 'title', 'section', 'videoFilename', 'fileSizeBytes', 'lessonCount', 'courseId']
        for field in required_fields:
            if field not in content_data:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Missing required field: {field}"
                )
        
        # Create the course content
        content = service.create_content(content_data)
        
        # Generate and add ETag for the newly created resource
        content_with_etag, etag = service.get_content_with_etag(str(content["_id"]))
        if etag:
            response.headers["ETag"] = etag
            response.headers["Location"] = f"/api/v1/course-contents/{content['_id']}"
            response.status_code = status.HTTP_201_CREATED
        
        logger.info(f"Admin {current_user.get('email')} created course content: {content['_id']}")
        return content
        
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating course content: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create course content"
        )

@router.put("/course-contents/{content_id}", response_model=Dict[str, Any])
async def update_course_content(
    content_id: str,
    content_data: Dict[str, Any],
    response: Response,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(admin_access)
):
    """Update a course content (admin only)"""
    try:
        if if_match:
            # Atomic update with ETag verification
            updated_content = service.atomic_update_content(content_id, content_data, if_match)
            if not updated_content:
                raise HTTPException(
                    status_code=status.HTTP_412_PRECONDITION_FAILED,
                    detail="Precondition Failed - ETag mismatch"
                )
        else:
            # Regular update without ETag verification
            updated_content, _ = service.update_content(content_id, content_data)
        
        if not updated_content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Course content not found"
            )
        
        # Generate new ETag for updated resource
        _, new_etag = service.get_content_with_etag(content_id)
        if new_etag:
            response.headers["ETag"] = new_etag
        
        logger.info(f"Admin {current_user.get('email')} updated course content: {content_id}")
        return updated_content
        
    except ValueError as e:
        if "ETag mismatch" in str(e):
            raise HTTPException(
                status_code=status.HTTP_412_PRECONDITION_FAILED,
                detail="Precondition Failed - Resource has been modified"
            )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error updating course content {content_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update course content"
        )

@router.patch("/course-contents/{content_id}", response_model=Dict[str, Any])
async def partial_update_course_content(
    content_id: str,
    content_data: Dict[str, Any],
    response: Response,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(admin_access)
):
    """Partially update a course content (admin only)"""
    try:
        if if_match:
            # Atomic update with ETag verification
            updated_content = service.atomic_update_content(content_id, content_data, if_match)
            if not updated_content:
                raise HTTPException(
                    status_code=status.HTTP_412_PRECONDITION_FAILED,
                    detail="Precondition Failed - ETag mismatch"
                )
        else:
            # Regular update without ETag verification
            updated_content, _ = service.update_content(content_id, content_data)
        
        if not updated_content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Course content not found"
            )
        
        # Generate new ETag for updated resource
        _, new_etag = service.get_content_with_etag(content_id)
        if new_etag:
            response.headers["ETag"] = new_etag
        
        logger.info(f"Admin {current_user.get('email')} partially updated course content: {content_id}")
        return updated_content
        
    except ValueError as e:
        if "ETag mismatch" in str(e):
            raise HTTPException(
                status_code=status.HTTP_412_PRECONDITION_FAILED,
                detail="Precondition Failed - Resource has been modified"
            )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Error partially updating course content {content_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update course content"
        )

@router.delete("/course-contents/{content_id}")
async def delete_course_content(
    content_id: str,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(admin_access)
):
    """Delete a course content (admin only)"""
    try:
        deleted, etag_match = service.delete_content(content_id, if_match)
        
        if not etag_match:
            raise HTTPException(
                status_code=status.HTTP_412_PRECONDITION_FAILED,
                detail="Precondition Failed - ETag mismatch"
            )
        
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Course content not found"
            )
        
        logger.info(f"Admin {current_user.get('email')} deleted course content: {content_id}")
        return {"message": "Course content deleted successfully"}
        
    except Exception as e:
        logger.error(f"Error deleting course content {content_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete course content"
        )

@router.post("/course-contents/bulk", response_model=Dict[str, Any])
async def bulk_create_course_contents(
    contents_data: List[Dict[str, Any]],
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(admin_access)
):
    """Bulk create course contents (admin only)"""
    try:
        created_contents = []
        errors = []
        
        for content_data in contents_data:
            try:
                content = service.create_content(content_data)
                created_contents.append(content)
            except Exception as e:
                errors.append({
                    "content_data": content_data,
                    "error": str(e)
                })
        
        logger.info(f"Admin {current_user.get('email')} bulk created {len(created_contents)} course contents")
        
        response_data = {
            "created": len(created_contents),
            "failed": len(errors),
            "contents": created_contents
        }
        
        if errors:
            response_data["errors"] = errors
        
        return response_data
        
    except Exception as e:
        logger.error(f"Error in bulk course content creation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to bulk create course contents"
        )

@router.put("/course-contents/bulk", response_model=Dict[str, Any])
async def bulk_update_course_contents(
    updates: List[Dict[str, Any]],
    service: CourseContentService = Depends(get_course_content_service),
    current_user: dict = Depends(admin_access)
):
    """Bulk update course contents (admin only)"""
    try:
        results = {
            "processed": 0,
            "updated": 0,
            "errors": []
        }
        
        for update_data in updates:
            try:
                content_id = update_data.get("_id")
                if not content_id:
                    results["errors"].append({"error": "Missing content ID", "data": update_data})
                    continue
                
                # Remove _id from update data as it's used for identification
                update_payload = {k: v for k, v in update_data.items() if k != "_id"}
                
                updated_content, _ = service.update_content(content_id, update_payload)
                if updated_content:
                    results["updated"] += 1
                
                results["processed"] += 1
                
            except Exception as e:
                results["errors"].append({
                    "content_id": update_data.get("_id"),
                    "error": str(e)
                })
                results["processed"] += 1
        
        logger.info(f"Admin {current_user.get('email')} bulk updated {results['updated']} course contents")
        return results
        
    except Exception as e:
        logger.error(f"Error in bulk course content update: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to bulk update course contents"
        )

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