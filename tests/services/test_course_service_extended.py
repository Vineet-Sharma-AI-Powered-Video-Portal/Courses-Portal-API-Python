from bson import ObjectId
from unittest.mock import MagicMock, patch
import pytest

from services.course_service import CourseService

@pytest.fixture
def fake_collection():
    col = MagicMock()

    # A sample existing course doc
    existing = {"_id": ObjectId(), "key": "k-exist", "title": "Existing", "folderName": "f", "sizeBytes": 100, "sectionCount":1, "totalVideos":1}
    col.find_one.return_value = existing

    # insert_one should return an object with inserted_id
    insert_result = MagicMock()
    insert_result.inserted_id = ObjectId()
    col.insert_one.return_value = insert_result

    # find_one returns created document when queried with inserted id
    def find_one(q, *a, **kw):
        if q.get("_id") == insert_result.inserted_id:
            # return a created-like doc
            return {"_id": insert_result.inserted_id, "key": "k-new", "title": "New Course", "folderName": "nf", "sizeBytes": 123, "sectionCount":2, "totalVideos":3}
        # default to existing
        return existing
    col.find_one.side_effect = find_one

    # update_one returns modified_count
    upd_res = MagicMock()
    upd_res.modified_count = 1
    col.update_one.return_value = upd_res

    # delete_one returns deleted_count
    del_res = MagicMock()
    del_res.deleted_count = 1
    col.delete_one.return_value = del_res

    return col

@patch('utils.validation.validate_course_data', lambda data: data)
def test_create_course_calls_insert_and_returns_serialized(fake_collection):
    svc = CourseService(fake_collection)
    data = {"key":"k-new","title":"New Course","folderName":"nf","sizeBytes":123,"sectionCount":2,"totalVideos":3}
    created = svc.create_course(data)
    assert created is not None
    assert created["key"] == "k-new"
    # Ensure insert_one was called
    assert fake_collection.insert_one.called

def test_update_course_with_matching_etag_returns_updated(fake_collection):
    svc = CourseService(fake_collection)
    # patch verify_etag to return True
    with patch('utils.etag.verify_etag', return_value=True):
        updated, etag_match = svc.update_course(str(fake_collection.find_one.return_value["_id"]), {"title":"Updated"}, if_match='some-etag')
        assert etag_match is True
        assert updated is not None
        assert isinstance(updated, dict)

def test_update_course_with_etag_mismatch_returns_false(fake_collection):
    svc = CourseService(fake_collection)
    # patch verify_etag to return False
    with patch('utils.etag.verify_etag', return_value=False):
        updated, etag_match = svc.update_course(str(fake_collection.find_one.return_value["_id"]), {"title":"Updated"}, if_match='bad-etag')
        assert etag_match is False
        assert updated is None

def test_atomic_update_raises_on_etag_mismatch(fake_collection):
    svc = CourseService(fake_collection)
    with patch('utils.etag.verify_etag', return_value=False):
        with pytest.raises(ValueError):
            svc.atomic_update_course(str(fake_collection.find_one.return_value["_id"]), {"title":"Updated"}, 'bad-etag')

def test_delete_course_with_matching_etag_returns_deleted(fake_collection):
    svc = CourseService(fake_collection)
    with patch('utils.etag.verify_etag', return_value=True):
        deleted, match = svc.delete_course(str(fake_collection.find_one.return_value["_id"]), if_match='ok')
        assert match is True
        assert deleted is True

def test_delete_course_with_etag_mismatch_returns_false(fake_collection):
    svc = CourseService(fake_collection)
    with patch('utils.etag.verify_etag', return_value=False):
        deleted, match = svc.delete_course(str(fake_collection.find_one.return_value["_id"]), if_match='bad')
        assert match is False
        assert deleted is False
