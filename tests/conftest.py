import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

# Provide a small helper to build test apps
@pytest.fixture
def make_app():
    apps = []

    def _make_app(router):
        app = FastAPI()
        app.include_router(router, prefix="/api/v1")
        client = TestClient(app)
        apps.append(client)
        return app, client

    yield _make_app
