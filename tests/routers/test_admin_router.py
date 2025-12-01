from fastapi.testclient import TestClient
from fastapi import FastAPI
import pytest

from routers import admin as admin_router_module

@pytest.fixture
def admin_app_client():
    app = FastAPI()
    app.include_router(admin_router_module.router, prefix="/api/v1")
    client = TestClient(app)
    return app, client

def test_admin_delete_course_success(admin_app_client):
    app, client = admin_app_client

    class FakeCourseService:
        def delete_course(self, course_id):
            # In admin router delete, service.delete_course returns truthy on success
            return True

    # Fake admin user dependency
    app.dependency_overrides[admin_router_module.get_course_service] = lambda: FakeCourseService()
    app.dependency_overrides[admin_router_module.get_current_admin_user] = lambda: {"_id":"adminid","roles":["admin"]}

    resp = client.delete("/api/v1/admin/courses/someid")
    assert resp.status_code == 200
    assert resp.json()["message"] == "Course deleted by admin"

def test_admin_delete_course_not_found(admin_app_client):
    app, client = admin_app_client

    class FakeCourseService:
        def delete_course(self, course_id):
            return False

    app.dependency_overrides[admin_router_module.get_course_service] = lambda: FakeCourseService()
    app.dependency_overrides[admin_router_module.get_current_admin_user] = lambda: {"_id":"adminid","roles":["admin"]}

    resp = client.delete("/api/v1/admin/courses/notfound")
    assert resp.status_code == 404
