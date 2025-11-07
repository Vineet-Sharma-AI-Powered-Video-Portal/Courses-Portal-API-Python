from typing import List
from pydantic import BaseModel, Field
from bson import ObjectId
from datetime import datetime
from .course import PyObjectId

class SectionAsset(BaseModel):
    filename: str
    filetype: str

class CourseSectionAssetsBase(BaseModel):
    sectionFolder: str
    sectionDocs: List = []
    sectionPDF: List = []
    sectionAssets: List[SectionAsset] = []
    courseId: PyObjectId

class CourseSectionAssetsCreate(CourseSectionAssetsBase):
    pass

class CourseSectionAssetsUpdate(BaseModel):
    sectionFolder: Optional[str] = None
    sectionDocs: Optional[List] = None
    sectionPDF: Optional[List] = None
    sectionAssets: Optional[List[SectionAsset]] = None
    courseId: Optional[PyObjectId] = None

class CourseSectionAssets(CourseSectionAssetsBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    createdAt: datetime
    updatedAt: datetime

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        schema_extra = {
            "example": {
                "_id": "690e3aeba665142da640b72b",
                "sectionFolder": "0. Websites you may like",
                "sectionDocs": [],
                "sectionPDF": [],
                "sectionAssets": [
                    {"filename": "Course.url", "filetype": "url"},
                    {"filename": "Course.url", "filetype": "url"}
                ],
                "courseId": "690e3aeba665142da640b72a",
                "createdAt": "2025-11-07T18:31:06.842Z",
                "updatedAt": "2025-11-07T18:31:06.842Z"
            }
        }