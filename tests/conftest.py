import pytest
from app import create_app
from app.extensions import db
from app.models import ROLE_ADMIN, ROLE_MEMBER, ROLE_PM, User
from config import TestConfig


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        admin = User(
            username="admin_test",
            email="admin@test.local",
            full_name="Test Admin",
            role=ROLE_ADMIN,
        )
        admin.set_password("Admin@123")

        pm = User(
            username="pm_test",
            email="pm@test.local",
            full_name="Test Manager",
            role=ROLE_PM,
        )
        pm.set_password("Manager@123")

        member = User(
            username="member_test",
            email="member@test.local",
            full_name="Test Member",
            role=ROLE_MEMBER,
        )
        member.set_password("Member@123")

        other_member = User(
            username="other_member",
            email="other@test.local",
            full_name="Other Member",
            role=ROLE_MEMBER,
        )
        other_member.set_password("Member@123")

        db.session.add_all([admin, pm, member, other_member])
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def login_as(client, username, password):
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=True,
    )
