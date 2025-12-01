from datetime import datetime, timedelta
from bson import ObjectId
import pytest

# Import the CourseModel from your project
from models.course import CourseModel

def test_create_course_minimal_fields():
    data = {
        "key": "course-key-1",
        "title": "Sample Course",
        "folderName": "sample-folder",
        "sizeBytes": 1024,
        "sectionCount": 3,
        "totalVideos": 10
    }
    course = CourseModel.create_course(data)
    assert course["key"] == data["key"]
    assert course["title"] == data["title"]
    assert "createdAt" in course and "updatedAt" in course
    assert course["sizeBytes"] == 1024
    assert course["sectionCount"] == 3
    assert course["totalVideos"] == 10

def test_update_course_sets_updatedAt():
    data = {"title": "New Title", "sectionCount": 5}
    update_doc = CourseModel.update_course(data)
    assert "updatedAt" in update_doc
    assert update_doc["title"] == "New Title"
    assert update_doc["sectionCount"] == 5

def test_serialize_course_converts_objectid_and_datetimes():
    # Simulate DB document
    oid = ObjectId()
    created = datetime.utcnow() - timedelta(days=1)
    updated = datetime.utcnow()
    doc = {
        "_id": oid,
        "key": "k",
        "title": "t",
        "folderName": "f",
        "sizeBytes": 123,
        "sectionCount": 1,
        "totalVideos": 1,
        "createdAt": created,
        "updatedAt": updated
    }
    serialized = CourseModel.serialize_course(doc)
    assert serialized["_id"] == str(oid)
    assert isinstance(serialized["createdAt"], str)
    assert isinstance(serialized["updatedAt"], str)
