from app.models import User
from tests.conftest import login_as


def test_app_starts_and_health_ok(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json() == {"status": "ok"}


def test_user_registration_works(client, app):
    res = client.post(
        "/register",
        data={
            "full_name": "New Student",
            "username": "student1",
            "email": "student1@test.local",
            "role": "Team Member",
            "password": "Password123",
            "confirm_password": "Password123",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Registration successful" in res.data
    with app.app_context():
        u = User.query.filter_by(username="student1").first()
        assert u is not None
        assert u.check_password("Password123")
        assert u.password_hash != "Password123"


def test_login_valid_and_invalid(client):
    bad = login_as(client, "pm_test", "WrongPassword")
    assert b"Invalid username/email or password" in bad.data

    good = login_as(client, "pm_test", "Manager@123")
    assert good.status_code == 200
    assert b"Dashboard" in good.data


def test_unauthorized_user_redirected_from_protected_pages(client):
    for path in ["/dashboard/", "/projects/", "/tasks/", "/tasks/kanban", "/tasks/gantt", "/reports/"]:
        res = client.get(path, follow_redirects=False)
        assert res.status_code == 302
        assert "/login" in res.headers["Location"]


def test_role_restriction_on_admin_users_page(client):
    login_as(client, "member_test", "Member@123")
    res = client.get("/admin/users")
    assert res.status_code == 403
