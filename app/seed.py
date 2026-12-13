import os
from datetime import date, timedelta

from app.extensions import db
from app.models import (
    Milestone,
    Notification,
    Project,
    ProjectMember,
    ROLE_ADMIN,
    ROLE_MEMBER,
    ROLE_PM,
    Task,
    User,
)


def seed_demo_data() -> bool:
    """Populate database with realistic demo data if empty. Returns True if seeded."""
    if User.query.first() is not None:
        return False

    admin_pw = os.environ.get("DEMO_ADMIN_PASSWORD", "Admin@123")
    pm_pw = os.environ.get("DEMO_PM_PASSWORD", "Manager@123")
    member_pw = os.environ.get("DEMO_MEMBER_PASSWORD", "Member@123")

    admin = User(
        username="admin",
        email="admin@smartpm.local",
        full_name="Aarav Sharma",
        role=ROLE_ADMIN,
    )
    admin.set_password(admin_pw)

    pm1 = User(
        username="priya.pm",
        email="priya@smartpm.local",
        full_name="Priya Nair",
        role=ROLE_PM,
    )
    pm1.set_password(pm_pw)

    pm2 = User(
        username="rohan.pm",
        email="rohan@smartpm.local",
        full_name="Rohan Verma",
        role=ROLE_PM,
    )
    pm2.set_password(pm_pw)

    m1 = User(
        username="ananya.dev",
        email="ananya@smartpm.local",
        full_name="Ananya Patel",
        role=ROLE_MEMBER,
    )
    m1.set_password(member_pw)

    m2 = User(
        username="karthik.dev",
        email="karthik@smartpm.local",
        full_name="Karthik Reddy",
        role=ROLE_MEMBER,
    )
    m2.set_password(member_pw)

    m3 = User(
        username="sneha.qa",
        email="sneha@smartpm.local",
        full_name="Sneha Kulkarni",
        role=ROLE_MEMBER,
    )
    m3.set_password(member_pw)

    db.session.add_all([admin, pm1, pm2, m1, m2, m3])
    db.session.flush()

    today = date.today()

    p1 = Project(
        name="Campus ERP Modernization",
        description="Upgrade student portal, attendance tracking, and exam scheduling modules with role-based access.",
        manager_id=pm1.id,
        start_date=today - timedelta(days=20),
        end_date=today + timedelta(days=25),
        status="Active",
        priority="High",
    )
    p2 = Project(
        name="Cloud Inventory Tracker",
        description="Real-time warehouse stock monitoring, barcode scanning API, and automated reorder alerts.",
        manager_id=pm2.id,
        start_date=today - timedelta(days=10),
        end_date=today + timedelta(days=35),
        status="Active",
        priority="Critical",
    )
    p3 = Project(
        name="Library Kiosk Redesign",
        description="Self-service book issue/return kiosk UI with accessibility improvements.",
        manager_id=pm1.id,
        start_date=today - timedelta(days=45),
        end_date=today - timedelta(days=5),
        status="Completed",
        priority="Medium",
    )
    p4 = Project(
        name="AI Attendance Analytics",
        description="Predictive absenteeism dashboard and automated weekly faculty reports.",
        manager_id=pm2.id,
        start_date=today + timedelta(days=3),
        end_date=today + timedelta(days=40),
        status="Planning",
        priority="Low",
    )

    db.session.add_all([p1, p2, p3, p4])
    db.session.flush()

    memberships = [
        ProjectMember(project_id=p1.id, user_id=m1.id),
        ProjectMember(project_id=p1.id, user_id=m2.id),
        ProjectMember(project_id=p1.id, user_id=m3.id),
        ProjectMember(project_id=p2.id, user_id=m1.id),
        ProjectMember(project_id=p2.id, user_id=m2.id),
        ProjectMember(project_id=p3.id, user_id=m2.id),
        ProjectMember(project_id=p3.id, user_id=m3.id),
        ProjectMember(project_id=p4.id, user_id=m1.id),
        ProjectMember(project_id=p4.id, user_id=m3.id),
    ]
    db.session.add_all(memberships)

    t1 = Task(
        title="Design Database Schema",
        description="Normalize ER diagram and define SQLAlchemy models for ERP.",
        project_id=p1.id,
        assigned_to_id=m1.id,
        start_date=today - timedelta(days=18),
        due_date=today - timedelta(days=10),
        priority="High",
        status="Completed",
        estimated_effort=12.0,
        actual_effort=11.0,
    )
    db.session.add(t1)
    db.session.flush()

    t2 = Task(
        title="Build Authentication API",
        description="Implement login, registration, and role-based session guards.",
        project_id=p1.id,
        assigned_to_id=m2.id,
        start_date=today - timedelta(days=10),
        due_date=today - timedelta(days=2),
        priority="Critical",
        status="In Progress",
        estimated_effort=16.0,
        actual_effort=10.5,
        depends_on_id=t1.id,
    )
    t3 = Task(
        title="Student Dashboard UI",
        description="Responsive Bootstrap 5 dashboard for attendance and grades.",
        project_id=p1.id,
        assigned_to_id=m1.id,
        start_date=today - timedelta(days=5),
        due_date=today + timedelta(days=2),
        priority="High",
        status="In Review",
        estimated_effort=14.0,
        actual_effort=12.0,
        depends_on_id=t1.id,
    )
    t4 = Task(
        title="Automated Integration Tests",
        description="Write Pytest suite for ERP endpoints and role permissions.",
        project_id=p1.id,
        assigned_to_id=m3.id,
        start_date=today + timedelta(days=1),
        due_date=today + timedelta(days=10),
        priority="Medium",
        status="To Do",
        estimated_effort=10.0,
        depends_on_id=t2.id,
    )
    t5 = Task(
        title="Barcode Scanner Endpoint",
        description="REST endpoint for processing SKU scans and stock adjustments.",
        project_id=p2.id,
        assigned_to_id=m1.id,
        start_date=today - timedelta(days=8),
        due_date=today + timedelta(days=1),
        priority="Critical",
        status="In Progress",
        estimated_effort=18.0,
        actual_effort=9.0,
    )
    t6 = Task(
        title="Low-Stock Alert Engine",
        description="Trigger in-app notifications when inventory drops below threshold.",
        project_id=p2.id,
        assigned_to_id=m2.id,
        start_date=today,
        due_date=today + timedelta(days=12),
        priority="High",
        status="To Do",
        estimated_effort=12.0,
    )
    t7 = Task(
        title="Kiosk Touch Layout",
        description="High-contrast touch-friendly UI for library kiosks.",
        project_id=p3.id,
        assigned_to_id=m2.id,
        start_date=today - timedelta(days=40),
        due_date=today - timedelta(days=20),
        priority="Medium",
        status="Completed",
        estimated_effort=15.0,
        actual_effort=14.5,
    )
    t8 = Task(
        title="Kiosk Accessibility Audit",
        description="Verify keyboard navigation and screen-reader labels.",
        project_id=p3.id,
        assigned_to_id=m3.id,
        start_date=today - timedelta(days=19),
        due_date=today - timedelta(days=7),
        priority="Low",
        status="Completed",
        estimated_effort=8.0,
        actual_effort=8.0,
    )
    t9 = Task(
        title="Collect Historical Attendance CSVs",
        description="Prepare anonymized semester dataset for model baseline.",
        project_id=p4.id,
        assigned_to_id=m1.id,
        start_date=today + timedelta(days=4),
        due_date=today + timedelta(days=15),
        priority="Low",
        status="To Do",
        estimated_effort=6.0,
    )

    db.session.add_all([t2, t3, t4, t5, t6, t7, t8, t9])

    milestones = [
        Milestone(
            project_id=p1.id,
            title="Alpha Release",
            due_date=today + timedelta(days=5),
            description="Core authentication and student dashboard ready for UAT.",
        ),
        Milestone(
            project_id=p1.id,
            title="Production Go-Live",
            due_date=today + timedelta(days=25),
            description="Full ERP rollout to campus.",
        ),
        Milestone(
            project_id=p2.id,
            title="API Freeze",
            due_date=today + timedelta(days=14),
            description="All warehouse scanner endpoints finalized.",
        ),
    ]
    db.session.add_all(milestones)

    notifs = [
        Notification(
            user_id=m1.id,
            title="Assigned to Project: Campus ERP Modernization",
            message="Priya Nair added you to Campus ERP Modernization.",
            category="project_assigned",
            link=f"/projects/{p1.id}",
        ),
        Notification(
            user_id=m2.id,
            title="New Task Assigned: Build Authentication API",
            message="You have been assigned 'Build Authentication API' in Campus ERP Modernization.",
            category="task_assigned",
            link="/tasks",
        ),
        Notification(
            user_id=pm1.id,
            title="Task In Review: Student Dashboard UI",
            message="Ananya Patel moved 'Student Dashboard UI' to In Review.",
            category="status_updated",
            link="/tasks",
        ),
    ]
    db.session.add_all(notifs)
    db.session.commit()
    return True
