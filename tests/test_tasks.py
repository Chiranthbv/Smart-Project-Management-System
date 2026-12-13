from datetime import date, timedelta
from app.extensions import db
from app.models import Project, ProjectMember, Task, User
from tests.conftest import login_as


def _seed_project_with_member(app):
    with app.app_context():
        pm = User.query.filter_by(username="pm_test").first()
        member = User.query.filter_by(username="member_test").first()
        proj = Project(
            name="Task Suite Project",
            manager_id=pm.id,
            start_date=date.today(),
            end_date=date.today() + timedelta(days=20),
            status="Active",
            priority="High",
        )
        db.session.add(proj)
        db.session.flush()
        db.session.add(ProjectMember(project_id=proj.id, user_id=member.id))
        db.session.commit()
        return proj.id, member.id


def test_task_creation_assignment_status_and_progress(client, app):
    proj_id, member_id = _seed_project_with_member(app)
    login_as(client, "pm_test", "Manager@123")

    today = date.today()
    # Create 2 tasks
    for title in ["Task One", "Task Two"]:
        res = client.post(
            "/tasks/create",
            data={
                "title": title,
                "project_id": proj_id,
                "assigned_to_id": member_id,
                "start_date": today.strftime("%Y-%m-%d"),
                "due_date": (today + timedelta(days=5)).strftime("%Y-%m-%d"),
                "priority": "High",
                "status": "To Do",
                "estimated_effort": 5,
                "depends_on_id": 0,
            },
            follow_redirects=True,
        )
        assert res.status_code == 200

    with app.app_context():
        proj = db.session.get(Project, proj_id)
        assert proj.total_tasks == 2
        assert proj.progress == 0.0
        task1 = Task.query.filter_by(title="Task One").first()
        task1_id = task1.id

    # Update task 1 status to Completed
    res_status = client.post(
        f"/tasks/{task1_id}/status",
        json={"status": "Completed"},
    )
    assert res_status.status_code == 200
    data = res_status.get_json()
    assert data["ok"] is True
    assert data["project_progress"] == 50.0


def test_invalid_task_dates_rejected(client, app):
    proj_id, member_id = _seed_project_with_member(app)
    login_as(client, "pm_test", "Manager@123")

    today = date.today()
    res = client.post(
        "/tasks/create",
        data={
            "title": "Bad Date Task",
            "project_id": proj_id,
            "assigned_to_id": member_id,
            "start_date": today.strftime("%Y-%m-%d"),
            "due_date": (today - timedelta(days=1)).strftime("%Y-%m-%d"),
            "priority": "Medium",
            "status": "To Do",
            "depends_on_id": 0,
        },
        follow_redirects=True,
    )
    assert b"Due date cannot be earlier than start date" in res.data


def test_user_cannot_modify_records_outside_permissions(client, app):
    proj_id, member_id = _seed_project_with_member(app)
    with app.app_context():
        task = Task(
            title="Restricted Task",
            project_id=proj_id,
            assigned_to_id=member_id,
            start_date=date.today(),
            due_date=date.today() + timedelta(days=3),
            status="To Do",
        )
        db.session.add(task)
        db.session.commit()
        task_id = task.id

    # Another member who is NOT assigned and NOT a member cannot edit/update/delete
    login_as(client, "other_member", "Member@123")
    assert client.post(f"/tasks/{task_id}/status", json={"status": "Completed"}).status_code == 403
    assert client.post(f"/tasks/{task_id}/delete").status_code == 403
    assert client.get(f"/projects/{proj_id}/edit").status_code == 403
