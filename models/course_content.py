from typing import Optional
from pydantic import BaseModel, Field
from bson import ObjectId
from datetime import datetime
from .course import PyObjectId

class CourseContentBase(BaseModel):
    courseTitle: str
    title: str
    section: str
    videoFilename: str
    fileSizeBytes: int
    lessonDescription: str = ""
    lessonCount: int
    lessonImg: str = ""
    topicThumb: str = ""
    lessonTranscript: str = ""
    sectionDocs: int = 0
    sectionPDF: int = 0
    sectionAssets: int = 0
    isYouTube: bool = False
    youTubePlayListURL: str = ""
    youTubeURL: str = ""
    courseId: PyObjectId

class CourseContentCreate(CourseContentBase):
    pass

class CourseContentUpdate(BaseModel):
    courseTitle: Optional[str] = None
    title: Optional[str] = None
    section: Optional[str] = None
    videoFilename: Optional[str] = None
    fileSizeBytes: Optional[int] = None
    lessonDescription: Optional[str] = None
    lessonCount: Optional[int] = None
    lessonImg: Optional[str] = None
    topicThumb: Optional[str] = None
    lessonTranscript: Optional[str] = None
    sectionDocs: Optional[int] = None
    sectionPDF: Optional[int] = None
    sectionAssets: Optional[int] = None
    isYouTube: Optional[bool] = None
    youTubePlayListURL: Optional[str] = None
    youTubeURL: Optional[str] = None
    courseId: Optional[PyObjectId] = None

class CourseContent(CourseContentBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    createdAt: datetime
    updatedAt: datetime

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        schema_extra = {
            "example": {
                "_id": "690e3aeca665142da640b91d",
                "courseTitle": "Course - Beginner to Advanced MLOps on GCP-CICD, Kubernetes Jenkins",
                "title": "1. Introduction to the Project",
                "section": "11. Smart Manufacturing Machines Efficiency Prediction with GITOPS, ArgoCD & Jenkins",
                "videoFilename": "1. Introduction to the Project.mp4",
                "fileSizeBytes": 157310221,
                "lessonDescription": "",
                "lessonCount": 14,
                "lessonImg": "",
                "topicThumb": "",
                "lessonTranscript": "WEBVTT\n\n00:01.310 --> 00:02.150\nSo hello everyone.",
                "sectionDocs": 0,
                "sectionPDF": 0,
                "sectionAssets": 3,
                "isYouTube": False,
                "youTubePlayListURL": "",
                "youTubeURL": "",
                "courseId": "690e3aeca665142da640b8af",
                "createdAt": "2025-11-07T18:31:08.039Z",
                "updatedAt": "2025-11-07T18:31:08.039Z"
            }
        }