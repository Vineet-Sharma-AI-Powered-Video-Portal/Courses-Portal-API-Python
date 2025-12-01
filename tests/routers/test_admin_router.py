from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from routers import admin as admin_router_module

@pytest.fixture
def admin_app_client():
    app = FastAPI()
    app.include_router(admin_router_module.router, prefix="/api/v1")
    client = TestClient(app)
    return app, client

def _apply_admin_auth_overrides(app):
    """Apply overrides for admin auth dependencies."""
    fake_admin = {"_id": "admin-id", "email": "admin@example.com", "roles": ["admin"], "is_admin": True}
    possible_deps = ["get_current_admin_user", "get_current_user", "get_current_active_user", "get_auth_service"]
    for dep_name in possible_deps:
        if hasattr(admin_router_module, dep_name):
            app.dependency_overrides[getattr(admin_router_module, dep_name)] = lambda: fake_admin

def test_admin_delete_course_success(admin_app_client):
    app, client = admin_app_client

    class FakeCourseService:
        def delete_course(self, course_id):
            return True

    app.dependency_overrides[admin_router_module.get_course_service] = lambda: FakeCourseService()
    _apply_admin_auth_overrides(app)

    resp = client.delete("/api/v1/admin/courses/someid")
    assert resp.status_code == 200
    assert resp.json()["message"] == "Course deleted by admin"

def test_admin_delete_course_not_found(admin_app_client):
    app, client = admin_app_client

    class FakeCourseService:
        def delete_course(self, course_id):
            return False

    app.dependency_overrides[admin_router_module.get_course_service] = lambda: FakeCourseService()
    _apply_admin_auth_overrides(app)

    resp = client.delete("/api/v1/admin/courses/notfound")
    assert resp.status_code == 404
