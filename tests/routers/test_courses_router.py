from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

# import the router module under test
from routers import courses as courses_router_module

@pytest.fixture
def app_and_client():
    app = FastAPI()
    app.include_router(courses_router_module.router, prefix="/api/v1")
    client = TestClient(app)
    return app, client

def _apply_auth_overrides(app):
    """Apply a set of common auth overrides for router tests."""
    # Provide a default fake user for any auth dependency used by the router
    fake_user = {"_id": "test-user-id", "email": "test@example.com", "roles": ["learner"], "is_admin": False}

    # Common dependency names used across the project - override if present
    possible_deps = [
        "get_current_user",
        "get_current_active_user",
        "get_current_user_optional",
        "get_current_active_user_optional",
        "get_current_admin_user",
        "get_auth_service",
    ]
    for dep_name in possible_deps:
        if hasattr(courses_router_module, dep_name):
            app.dependency_overrides[getattr(courses_router_module, dep_name)] = lambda: fake_user

def test_get_courses_endpoint_returns_list(app_and_client):
    app, client = app_and_client

    # Make a fake service with get_all_courses
    class FakeService:
        def get_all_courses(self, skip=0, limit=100):
            return [{"_id":"1","key":"k1","title":"t1"}]

    # override service dependency (the function defined in the module)
    app.dependency_overrides[courses_router_module.get_course_service] = lambda: FakeService()

    # Apply auth overrides so routes that require auth succeed
    _apply_auth_overrides(app)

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
                return ({"_id":"exists","key":"k","title":"t"}, "etag-123")
            return (None, None)

    app.dependency_overrides[courses_router_module.get_course_service] = lambda: FakeService()
    _apply_auth_overrides(app)

    # existing
    res = client.get("/api/v1/courses/exists")
    assert res.status_code == 200
    assert res.headers.get("ETag") == "etag-123"
    assert res.json()["key"] == "k"

    # missing
    res2 = client.get("/api/v1/courses/missing")
    assert res2.status_code == 404
