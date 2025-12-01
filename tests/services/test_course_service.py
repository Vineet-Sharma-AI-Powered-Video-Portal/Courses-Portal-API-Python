from bson import ObjectId
from unittest.mock import MagicMock
import pytest

from services.course_service import CourseService

@pytest.fixture
def fake_collection():
    col = MagicMock()

    # find() will return an iterable; simulate two course docs
    doc1 = {"_id": ObjectId(), "key": "k1", "title": "t1", "folderName": "f1", "sizeBytes": 10, "sectionCount":1, "totalVideos":1, "createdAt": None, "updatedAt": None}
    doc2 = {"_id": ObjectId(), "key": "k2", "title": "t2", "folderName": "f2", "sizeBytes": 20, "sectionCount":2, "totalVideos":2, "createdAt": None, "updatedAt": None}
    # Simulate cursor chaining .skip().limit() returning list
    fake_cursor = MagicMock()
    fake_cursor.skip.return_value.limit.return_value = [doc1, doc2]
    col.find.return_value = fake_cursor

    # find_one: return doc1 when called with specific _id, else None
    def find_one(q, *args, **kwargs):
        if q.get("_id") == doc1["_id"]:
            return doc1
        return None

    col.find_one.side_effect = find_one
    return col

def test_get_all_courses_returns_serialized_list(fake_collection):
    svc = CourseService(fake_collection)
    result = svc.get_all_courses(skip=0, limit=10)
    # Should be a list of serialized dicts
    assert isinstance(result, list)
    assert len(result) == 2
    assert all(isinstance(r, dict) for r in result)
    # each serialized should have keys like 'key' and 'title'
    assert result[0]["key"] == "k1"

def test_get_course_by_id_invalid_returns_none(fake_collection):
    svc = CourseService(fake_collection)
    # invalid object id string
    res = svc.get_course_by_id("not-a-valid-id")
    assert res is None

def test_get_course_by_id_valid_returns_serialized(fake_collection):
    svc = CourseService(fake_collection)
    # pass the string of doc1's _id
    doc1 = fake_collection.find.return_value.skip.return_value.limit.return_value[0]
    res = svc.get_course_by_id(str(doc1["_id"]))
    assert isinstance(res, dict)
    assert res["key"] == "k1"
