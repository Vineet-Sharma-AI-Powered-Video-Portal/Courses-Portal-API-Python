from fastapi import Response
from fastapi.testclient import TestClient
from unittest.mock import MagicMock
import pytest

from routers import courses as courses_router_module
from fastapi import FastAPI

@pytest.fixture
def app_and_client():
    app = FastAPI()
    app.include_router(courses_router_module.router, prefix="/api/v1")
    client = TestClient(app)
    return app, client

def test_get_courses_endpoint_returns_list(app_and_client):
    app, client = app_and_client

    # Make a fake service with get_all_courses
    class FakeService:
        def get_all_courses(self, skip=0, limit=100):
            return [{"_id":"1","key":"k1","title":"t1"}]

    # override dependency (the function defined in the module)
    app.dependency_overrides[courses_router_module.get_course_service] = lambda: FakeService()
    res = client.get("/api/v1/courses")
    assert res.status_code == 200
    json = res.json()
    assert isinstance(json, list)
    assert json[0]["key"] == "k1"

def test_get_course_by_id_endpoint_returns_course_or_404(app_and_client):
    app, client = app_and_client

    class FakeService:
        def get_course_with_etag(self, course_id):
            if course_id == "exists":
                # return (course, etag)
                return ({"_id":"exists","key":"k","title":"t"}, "etag-123")
            return (None, None)

    app.dependency_overrides[courses_router_module.get_course_service] = lambda: FakeService()

    # existing
    res = client.get("/api/v1/courses/exists")
    assert res.status_code == 200
    assert res.headers.get("ETag") == "etag-123"
    assert res.json()["key"] == "k"

    # missing
    res2 = client.get("/api/v1/courses/missing")
    assert res2.status_code == 404
