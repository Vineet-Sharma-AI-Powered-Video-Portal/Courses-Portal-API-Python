from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List

from db.conn import get_database
from services.course_section_assets_service import CourseSectionAssetsService
from models.course_section_assets import CourseSectionAssets, CourseSectionAssetsCreate, CourseSectionAssetsUpdate

router = APIRouter()

def get_course_section_assets_service():
    db = get_database()
    collection = db["courseSectionAssets"]
    return CourseSectionAssetsService(collection)

@router.get("/course-section-assets", response_model=List[CourseSectionAssets])
async def get_course_section_assets(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service)
):
    return await service.get_all_assets(skip=skip, limit=limit)

@router.get("/course-section-assets/{assets_id}", response_model=CourseSectionAssets)
async def get_course_section_assets_by_id(
    assets_id: str,
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service)
):
    assets = await service.get_assets_by_id(assets_id)
    if not assets:
        raise HTTPException(status_code=404, detail="Course section assets not found")
    return assets

@router.get("/courses/{course_id}/section-assets", response_model=List[CourseSectionAssets])
async def get_section_assets_by_course(
    course_id: str,
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service)
):
    return await service.get_assets_by_course(course_id)

@router.post("/course-section-assets", response_model=CourseSectionAssets)
async def create_course_section_assets(
    assets: CourseSectionAssetsCreate,
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service)
):
    return await service.create_assets(assets)

@router.put("/course-section-assets/{assets_id}", response_model=CourseSectionAssets)
async def update_course_section_assets(
    assets_id: str,
    assets: CourseSectionAssetsUpdate,
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service)
):
    updated_assets = await service.update_assets(assets_id, assets)
    if not updated_assets:
        raise HTTPException(status_code=404, detail="Course section assets not found")
    return updated_assets

@router.delete("/course-section-assets/{assets_id}")
async def delete_course_section_assets(
    assets_id: str,
    service: CourseSectionAssetsService = Depends(get_course_section_assets_service)
):
    deleted = await service.delete_assets(assets_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Course section assets not found")
    return {"message": "Course section assets deleted successfully"}