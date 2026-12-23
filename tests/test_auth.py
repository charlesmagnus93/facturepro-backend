import pytest
from fastapi.testclient import TestClient

from app.main import app


def register(phone):
    return TestClient(app).post(
        "/auth/register", json={"phone": phone, "password": "secret1", "full_name": "Test"}
    )


def login(phone):
    return TestClient(app).post("/auth/login", data={"username": phone, "password": "secret1"})


@pytest.mark.parametrize("typed", ["90 00 00 01", "+228 90 00 00 01", "0022890000001"])
def test_login_accepts_any_writing_of_the_number(typed):
    register("90000001")
    assert login(typed).status_code == 200


def test_number_registered_with_prefix_is_found_without_it():
    register("+228 90 00 00 01")
    assert login("90000001").status_code == 200
    assert register("90000001").status_code == 400


def test_other_or_empty_number_is_refused():
    register("90000001")
    assert login("90000002").status_code == 401
    assert login("abc").status_code == 401
