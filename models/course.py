from typing import List, Optional
from pydantic import BaseModel, Field
from bson import ObjectId
from datetime import datetime

class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid objectid")
        return ObjectId(v)

    @classmethod
    def __modify_schema__(cls, field_schema):
        field_schema.update(type="string")

class CourseAsset(BaseModel):
    filename: str
    filetype: str

class CourseBase(BaseModel):
    key: str
    title: str
    folderName: str
    sizeBytes: int
    courseDescription: str = ""
    courseDescriptionQandA: str = ""
    courseImg: str = ""
    courseThumb: str = ""
    sectionCount: int
    totalVideos: int
    isYouTube: bool = False
    youTubePlayListURL: str = ""
    courseAssets: List[CourseAsset] = []

class CourseCreate(CourseBase):
    pass

class CourseUpdate(BaseModel):
    key: Optional[str] = None
    title: Optional[str] = None
    folderName: Optional[str] = None
    sizeBytes: Optional[int] = None
    courseDescription: Optional[str] = None
    courseDescriptionQandA: Optional[str] = None
    courseImg: Optional[str] = None
    courseThumb: Optional[str] = None
    sectionCount: Optional[int] = None
    totalVideos: Optional[int] = None
    isYouTube: Optional[bool] = None
    youTubePlayListURL: Optional[str] = None
    courseAssets: Optional[List[CourseAsset]] = None

class Course(CourseBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    createdAt: datetime
    updatedAt: datetime

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        schema_extra = {
            "example": {
                "_id": "690e3aeba665142da640b72a",
                "key": "Course - AWS Certified Solutions Architect - Professional 2025 [NEW]",
                "title": "AWS Certified Solutions Architect - Professional 2025 [NEW]",
                "folderName": "Course - AWS Certified Solutions Architect - Professional 2025 [NEW]",
                "sizeBytes": 23831815667,
                "courseDescription": "",
                "courseDescriptionQandA": "",
                "courseImg": "",
                "courseThumb": "",
                "sectionCount": 20,
                "totalVideos": 368,
                "isYouTube": False,
                "youTubePlayListURL": "",
                "courseAssets": [
                    {"filename": "[Course.Me].url", "filetype": "url"},
                    {"filename": "[Course.NET].url", "filetype": "url"}
                ],
                "createdAt": "2025-11-07T18:31:07.065Z",
                "updatedAt": "2025-11-07T18:31:07.065Z"
            }
        }