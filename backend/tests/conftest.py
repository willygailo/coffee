import os
import pytest
from app import create_app
from app.extensions import db as _db
from app.models import User, Category, MenuItem, Table


@pytest.fixture(scope="session")
def app():
    os.environ["SECRET_KEY"] = "test-secret-key"
    app = create_app()
    app.config.update({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "WTF_CSRF_ENABLED": False,
        "SERVER_NAME": "localhost",
    })
    return app


@pytest.fixture(scope="function")
def db(app):
    with app.app_context():
        _db.create_all()
        yield _db
        _db.session.rollback()
        _db.drop_all()


@pytest.fixture(scope="function")
def client(app, db):
    return app.test_client()


@pytest.fixture(scope="function")
def runner(app):
    return app.test_cli_runner()


@pytest.fixture(scope="function")
def auth_headers():
    return {"X-Requested-With": "XMLHttpRequest"}
