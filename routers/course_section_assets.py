from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Dict, Any

from db.conn import get_database
from services.course_section_assets_service import CourseSectionAssetsService
from auth.dependencies import get_current_active_user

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
    current_user: dict = Depends(get_current_active_user)
):
    return service.get_all_assets(skip=skip, limit=limit)

@router.get("/course-section-assets/{assets_id}", response_model=Dict[str, Any])
async def get_course_section_assets_by_id(
    assets_id: str,
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_current_active_user)
):
    assets = service.get_assets_by_id(assets_id)
    if not assets:
        raise HTTPException(status_code=404, detail="Course section assets not found")
    return assets

@router.get("/courses/{course_id}/section-assets", response_model=List[Dict[str, Any]])
async def get_section_assets_by_course(
    course_id: str,
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_current_active_user)
):
    return service.get_assets_by_course(course_id)

@router.post("/course-section-assets", response_model=Dict[str, Any])
async def create_course_section_assets(
    assets_data: Dict[str, Any],
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_current_active_user)
):
    try:
        return service.create_assets(assets_data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/course-section-assets/{assets_id}", response_model=Dict[str, Any])
async def update_course_section_assets(
    assets_id: str,
    assets_data: Dict[str, Any],
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_current_active_user)
):
    updated_assets = service.update_assets(assets_id, assets_data)
    if not updated_assets:
        raise HTTPException(status_code=404, detail="Course section assets not found")
    return updated_assets

@router.delete("/course-section-assets/{assets_id}")
async def delete_course_section_assets(
    assets_id: str,
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service),
    current_user: dict = Depends(get_current_active_user)
):
    deleted = service.delete_assets(assets_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Course section assets not found")
    return {"message": "Course section assets deleted successfully"}