from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from routers import courses as courses_router_module

@pytest.fixture
def app_client():
    app = FastAPI()
    app.include_router(courses_router_module.router, prefix="/api/v1")
    client = TestClient(app)
    return app, client

def _apply_auth_overrides(app):
    fake_user = {"_id": "test-user-id", "email": "test@example.com", "roles": ["learner"], "is_admin": False}
    possible_deps = ["get_current_user", "get_current_user_optional", "get_current_active_user", "get_current_active_user_optional", "get_auth_service"]
    for dep_name in possible_deps:
        if hasattr(courses_router_module, dep_name):
            app.dependency_overrides[getattr(courses_router_module, dep_name)] = lambda: fake_user

def test_put_with_if_match_etag_mismatch_returns_412(app_client):
    app, client = app_client

    class FakeService:
        def atomic_update_course(self, course_id, data, if_match):
            return None

        def update_course(self, course_id, data):
            return (None, False)

        def get_course_with_etag(self, course_id):
            return (None, None)

    app.dependency_overrides[courses_router_module.get_course_service] = lambda: FakeService()
    _apply_auth_overrides(app)

    resp = client.put("/api/v1/courses/someid", json={"title":"x"}, headers={"If-Match":"\"bad\""})
    assert resp.status_code == 412

def test_delete_with_if_match_etag_mismatch_returns_412(app_client):
    app, client = app_client

    class FakeService:
        def delete_course(self, course_id, if_match):
            return (False, False)

    app.dependency_overrides[courses_router_module.get_course_service] = lambda: FakeService()
    _apply_auth_overrides(app)

    resp = client.delete("/api/v1/courses/someid", headers={"If-Match":"\"bad\""})
    assert resp.status_code == 412
