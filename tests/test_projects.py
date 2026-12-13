from datetime import date, timedelta
from app.extensions import db
from app.models import Project, Task, User
from tests.conftest import login_as


def test_project_creation_and_editing(client, app):
    login_as(client, "pm_test", "Manager@123")
    with app.app_context():
        pm = User.query.filter_by(username="pm_test").first()
        member = User.query.filter_by(username="member_test").first()
        pm_id, member_id = pm.id, member.id

    today = date.today()
    res = client.post(
        "/projects/create",
        data={
            "name": "Smart Campus App",
            "description": "Mobile and web portal",
            "manager_id": pm_id,
            "start_date": today.strftime("%Y-%m-%d"),
            "end_date": (today + timedelta(days=15)).strftime("%Y-%m-%d"),
            "status": "Active",
            "priority": "High",
            "member_ids": [member_id],
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Smart Campus App" in res.data

    with app.app_context():
        proj = Project.query.filter_by(name="Smart Campus App").first()
        assert proj is not None
        proj_id = proj.id

    edit_res = client.post(
        f"/projects/{proj_id}/edit",
        data={
            "name": "Smart Campus App v2",
            "description": "Updated description",
            "manager_id": pm_id,
            "start_date": today.strftime("%Y-%m-%d"),
            "end_date": (today + timedelta(days=20)).strftime("%Y-%m-%d"),
            "status": "Active",
            "priority": "Critical",
            "member_ids": [member_id],
        },
        follow_redirects=True,
    )
    assert edit_res.status_code == 200
    assert b"Smart Campus App v2" in edit_res.data


def test_invalid_project_dates_rejected(client, app):
    login_as(client, "pm_test", "Manager@123")
    with app.app_context():
        pm_id = User.query.filter_by(username="pm_test").first().id

    today = date.today()
    res = client.post(
        "/projects/create",
        data={
            "name": "Invalid Date Project",
            "manager_id": pm_id,
            "start_date": today.strftime("%Y-%m-%d"),
            "end_date": (today - timedelta(days=3)).strftime("%Y-%m-%d"),
            "status": "Planning",
            "priority": "Low",
        },
        follow_redirects=True,
    )
    assert b"End date cannot be earlier than start date" in res.data
    with app.app_context():
        assert Project.query.filter_by(name="Invalid Date Project").first() is None


def test_project_delete_cascades_tasks(client, app):
    login_as(client, "pm_test", "Manager@123")
    with app.app_context():
        pm = User.query.filter_by(username="pm_test").first()
        proj = Project(
            name="Cascade Test Project",
            manager_id=pm.id,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=10),
        )
        db.session.add(proj)
        db.session.flush()
        db.session.add(
            Task(
                title="Orphan Check Task",
                project_id=proj.id,
                start_date=date.today(),
                due_date=date.today() + timedelta(days=2),
            )
        )
        db.session.commit()
        proj_id = proj.id

    res = client.post(f"/projects/{proj_id}/delete", follow_redirects=True)
    assert res.status_code == 200
    with app.app_context():
        assert db.session.get(Project, proj_id) is None
        assert Task.query.filter_by(project_id=proj_id).count() == 0
