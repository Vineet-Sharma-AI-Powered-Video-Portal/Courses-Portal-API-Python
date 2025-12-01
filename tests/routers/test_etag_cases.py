from fastapi.testclient import TestClient
from fastapi import FastAPI
from unittest.mock import patch
import pytest

from routers import courses as courses_router_module

@pytest.fixture
def app_client():
    app = FastAPI()
    app.include_router(courses_router_module.router, prefix="/api/v1")
    client = TestClient(app)
    return app, client

def test_put_with_if_match_etag_mismatch_returns_412(app_client):
    app, client = app_client

    class FakeService:
        def atomic_update_course(self, course_id, data, if_match):
            # simulate ETag mismatch by returning None (router will raise 412)
            return None

        def update_course(self, course_id, data):
            return (None, False)

        def get_course_with_etag(self, course_id):
            return (None, None)

    app.dependency_overrides[courses_router_module.get_course_service] = lambda: FakeService()
    # attempt to update with If-Match header
    resp = client.put("/api/v1/courses/someid", json={"title":"x"}, headers={"If-Match":"\"bad\""})
    assert resp.status_code == 412

def test_delete_with_if_match_etag_mismatch_returns_412(app_client):
    app, client = app_client

    class FakeService:
        def delete_course(self, course_id, if_match):
            # return (deleted, etag_match)
            return (False, False)

    app.dependency_overrides[courses_router_module.get_course_service] = lambda: FakeService()
    resp = client.delete("/api/v1/courses/someid", headers={"If-Match":"\"bad\""})
    assert resp.status_code == 412
