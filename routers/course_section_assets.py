from fastapi import APIRouter, HTTPException, Depends, Query, Header, Response
from typing import List, Dict, Any, Optional

from db.conn import get_database
from services.course_section_assets_service import CourseSectionAssetsService
from auth.config import get_optional_user
from utils.etag import generate_etag, verify_if_none_match

router = APIRouter()

def get_course_section_assets_service():
    db = get_database()
    collection = db["courseSectionAssets"]
    return CourseSectionAssetsService(collection)

@router.get("/course-section-assets", response_model=List[Dict[str, Any]])
async def get_course_section_assets(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    return service.get_all_assets(skip=skip, limit=limit)

@router.get("/course-section-assets/{assets_id}", response_model=Dict[str, Any])
async def get_course_section_assets_by_id(
    assets_id: str,
    response: Response,
    if_none_match: Optional[str] = Header(None, alias="If-None-Match"),
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    assets, etag = service.get_assets_with_etag(assets_id)
    if not assets:
        raise HTTPException(status_code=404, detail="Course section assets not found")
    
    # Check If-None-Match for conditional GET
    if if_none_match and verify_if_none_match(assets, if_none_match):
        response.status_code = 304  # Not Modified
        return Response(content=None, status_code=304)
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return assets

@router.head("/course-section-assets/{assets_id}")
async def head_course_section_assets(
    assets_id: str,
    response: Response,
    if_none_match: Optional[str] = Header(None, alias="If-None-Match"),
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    """HEAD request to get course section assets metadata including ETag"""
    assets, etag = service.get_assets_with_etag(assets_id)
    if not assets:
        raise HTTPException(status_code=404, detail="Course section assets not found")
    
    # Check If-None-Match for conditional HEAD
    if if_none_match and verify_if_none_match(assets, if_none_match):
        response.status_code = 304  # Not Modified
        return Response(content=None, status_code=304)
    
    # Add ETag to response headers
    if etag:
        response.headers["ETag"] = etag
        response.headers["Cache-Control"] = "must-revalidate"
    
    return Response(headers=dict(response.headers))

# ... rest of the course_section_assets router remains the same

@router.get("/courses/{course_id}/section-assets", response_model=List[Dict[str, Any]])
async def get_section_assets_by_course(
    course_id: str,
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    return service.get_assets_by_course(course_id)

@router.post("/course-section-assets", response_model=Dict[str, Any])
async def create_course_section_assets(
    assets_data: Dict[str, Any],
    response: Response,
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    try:
        assets = service.create_assets(assets_data)
        
        # Generate and add ETag for the newly created resource
        assets_with_etag, etag = service.get_assets_with_etag(str(assets["_id"]))
        if etag:
            response.headers["ETag"] = etag
            response.headers["Location"] = f"/api/v1/course-section-assets/{assets['_id']}"
            response.status_code = 201  # Created
        
        return assets
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/course-section-assets/{assets_id}", response_model=Dict[str, Any])
async def update_course_section_assets(
    assets_id: str,
    assets_data: Dict[str, Any],
    response: Response,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    try:
        if if_match:
            # Atomic update with ETag verification
            updated_assets = service.atomic_update_assets(assets_id, assets_data, if_match)
            if not updated_assets:
                raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
        else:
            # Regular update without ETag verification
            updated_assets, _ = service.update_assets(assets_id, assets_data)
        
        if not updated_assets:
            raise HTTPException(status_code=404, detail="Course section assets not found")
        
        # Generate new ETag for updated resource
        _, new_etag = service.get_assets_with_etag(assets_id)
        if new_etag:
            response.headers["ETag"] = new_etag
        
        return updated_assets
        
    except ValueError as e:
        if "ETag mismatch" in str(e):
            raise HTTPException(status_code=412, detail="Precondition Failed - Resource has been modified")
        raise HTTPException(status_code=400, detail=str(e))

@router.patch("/course-section-assets/{assets_id}", response_model=Dict[str, Any])
async def partial_update_course_section_assets(
    assets_id: str,
    assets_data: Dict[str, Any],
    response: Response,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    try:
        if if_match:
            # Atomic update with ETag verification
            updated_assets = service.atomic_update_assets(assets_id, assets_data, if_match)
            if not updated_assets:
                raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
        else:
            # Regular update without ETag verification
            updated_assets, _ = service.update_assets(assets_id, assets_data)
        
        if not updated_assets:
            raise HTTPException(status_code=404, detail="Course section assets not found")
        
        # Generate new ETag for updated resource
        _, new_etag = service.get_assets_with_etag(assets_id)
        if new_etag:
            response.headers["ETag"] = new_etag
        
        return updated_assets
        
    except ValueError as e:
        if "ETag mismatch" in str(e):
            raise HTTPException(status_code=412, detail="Precondition Failed - Resource has been modified")
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/course-section-assets/{assets_id}")
async def delete_course_section_assets(
    assets_id: str,
    if_match: Optional[str] = Header(None, alias="If-Match"),
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_optional_user)
):
    deleted, etag_match = service.delete_assets(assets_id, if_match)
    
    if not etag_match:
        raise HTTPException(status_code=412, detail="Precondition Failed - ETag mismatch")
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Course section assets not found")
    
    return {"message": "Course section assets deleted successfully"}