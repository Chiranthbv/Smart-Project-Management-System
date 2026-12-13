from datetime import date, timedelta
from app.extensions import db
from app.models import Project, Task, User
from tests.conftest import login_as


def test_dashboard_calculations_match_database(client, app):
    with app.app_context():
        pm = User.query.filter_by(username="pm_test").first()
        member = User.query.filter_by(username="member_test").first()
        p = Project(
            name="Analytics Project",
            manager_id=pm.id,
            start_date=date.today() - timedelta(days=5),
            end_date=date.today() + timedelta(days=10),
            status="Active",
            priority="High",
        )
        db.session.add(p)
        db.session.flush()
        db.session.add_all(
            [
                Task(
                    title="Done Task",
                    project_id=p.id,
                    assigned_to_id=member.id,
                    start_date=date.today() - timedelta(days=4),
                    due_date=date.today() - timedelta(days=1),
                    status="Completed",
                ),
                Task(
                    title="Overdue Task",
                    project_id=p.id,
                    assigned_to_id=member.id,
                    start_date=date.today() - timedelta(days=4),
                    due_date=date.today() - timedelta(days=1),
                    status="In Progress",
                ),
            ]
        )
        db.session.commit()

    login_as(client, "admin_test", "Admin@123")
    res = client.get("/dashboard/")
    assert res.status_code == 200
    assert b"Analytics Project" in res.data
    assert b"Overdue Task" in res.data
    assert b"50.0%" in res.data
