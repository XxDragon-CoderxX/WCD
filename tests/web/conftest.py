import re

import pytest

from pegwell import create_app, db, seed


@pytest.fixture
def app(tmp_path, today):
    path = tmp_path / "web.db"
    conn = db.connect(path)
    seed.build(conn, demo=True)
    conn.close()
    return create_app(path, "test-key", dev=True)


class Visitor:
    """A test browser that fills in the form token by itself."""

    def __init__(self, app):
        self.client = app.test_client()

    def get(self, path, **options):
        return self.client.get(path, **options)

    def token(self):
        return re.search(r'name="token" value="([^"]+)"', self.get("/credits").text).group(1)

    def post(self, path, data=None, **options):
        return self.client.post(path, data={"token": self.token(), **(data or {})}, **options)

    def sign_in(self, name):
        answer = self.post("/sign-in", {"email": f"{name}@pegwell.example", "password": seed.DEMO_PASSWORD})
        assert answer.status_code == 302
        return self


@pytest.fixture
def visitor(app):
    return Visitor(app)


@pytest.fixture
def choir(app):
    return Visitor(app).sign_in("choir")


@pytest.fixture
def steward(app):
    return Visitor(app).sign_in("steward")


@pytest.fixture
def conn(app):
    connection = db.connect(app.config["DATABASE"])
    yield connection
    connection.close()
