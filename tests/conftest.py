import pytest
from app import create_app


@pytest.fixture
def app(tmp_path):
    database_path = tmp_path / "test.db"
    upload_path = tmp_path / "uploads"

    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-secret-key",
        "DATABASE": str(database_path),
        "UPLOAD_FOLDER": str(upload_path),
    })

    yield app


@pytest.fixture
def client(app):
    return app.test_client()
