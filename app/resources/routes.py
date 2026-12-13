from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models import Project, ProjectMember, ROLE_ADMIN, ROLE_PM, Task, User
from app.utils import can_manage_project, create_notification, get_accessible_projects_query, role_required

resources_bp = Blueprint("resources", __name__, url_prefix="/resources")

OVERLOAD_THRESHOLD = 4


@resources_bp.route("/")
@login_required
def index():
    users = User.query.order_by(User.full_name.asc()).all()
    projects = get_accessible_projects_query(current_user).order_by(Project.name.asc()).all()

    resource_rows = []
    for u in users:
        assigned_projects = [
            pm.project for pm in u.project_memberships
        ]
        # Include projects managed by the user
        for mp in u.managed_projects:
            if mp not in assigned_projects:
                assigned_projects.append(mp)

        tasks = u.assigned_tasks
        pending_count = sum(1 for t in tasks if t.status != "Completed")
        completed_count = sum(1 for t in tasks if t.status == "Completed")
        overdue_count = sum(1 for t in tasks if t.is_overdue)

        if pending_count >= OVERLOAD_THRESHOLD:
            workload_label = "Overloaded"
            workload_badge = "danger"
        elif pending_count >= 2:
            workload_label = "Moderate"
            workload_badge = "warning"
        else:
            workload_label = "Available"
            workload_badge = "success"

        resource_rows.append(
            {
                "user": u,
                "assigned_projects": assigned_projects,
                "total_tasks": len(tasks),
                "pending_tasks": pending_count,
                "completed_tasks": completed_count,
                "overdue_tasks": overdue_count,
                "workload_label": workload_label,
                "workload_badge": workload_badge,
                "is_overloaded": pending_count >= OVERLOAD_THRESHOLD,
            }
        )

    manageable_projects = [p for p in projects if can_manage_project(current_user, p)]
    unassigned_tasks = (
        Task.query.filter(
            Task.assigned_to_id.is_(None),
            Task.project_id.in_([p.id for p in manageable_projects]),
        ).all()
        if manageable_projects
        else []
    )

    return render_template(
        "resources/index.html",
        resource_rows=resource_rows,
        manageable_projects=manageable_projects,
        unassigned_tasks=unassigned_tasks,
        users=users,
        overload_threshold=OVERLOAD_THRESHOLD,
    )


@resources_bp.route("/assign-project", methods=["POST"])
@login_required
@role_required(ROLE_ADMIN, ROLE_PM)
def assign_to_project():
    project_id = request.form.get("project_id", type=int)
    user_id = request.form.get("user_id", type=int)

    project = db.session.get(Project, project_id) if project_id else None
    user = db.session.get(User, user_id) if user_id else None

    if not project or not user or not can_manage_project(current_user, project):
        flash("Invalid project or permission denied.", "danger")
        return redirect(url_for("resources.index"))

    existing = ProjectMember.query.filter_by(
        project_id=project.id, user_id=user.id
    ).first()
    if existing:
        flash(f"{user.full_name} is already assigned to '{project.name}'.", "info")
    else:
        db.session.add(ProjectMember(project_id=project.id, user_id=user.id))
        if user.id != current_user.id:
            create_notification(
                user_id=user.id,
                title=f"Assigned to Project: {project.name}",
                message=f"{current_user.full_name} assigned you to '{project.name}'.",
                category="project_assigned",
                link=f"/projects/{project.id}",
            )
        db.session.commit()
        flash(f"Assigned {user.full_name} to '{project.name}'.", "success")

    return redirect(url_for("resources.index"))


@resources_bp.route("/assign-task", methods=["POST"])
@login_required
@role_required(ROLE_ADMIN, ROLE_PM)
def assign_task():
    task_id = request.form.get("task_id", type=int)
    user_id = request.form.get("user_id", type=int)

    task = db.session.get(Task, task_id) if task_id else None
    user = db.session.get(User, user_id) if user_id else None

    if not task or not user or not can_manage_project(current_user, task.project):
        flash("Invalid task or permission denied.", "danger")
        return redirect(url_for("resources.index"))

    task.assigned_to_id = user.id
    if user.id != current_user.id:
        create_notification(
            user_id=user.id,
            title=f"New Task Assigned: {task.title}",
            message=f"{current_user.full_name} assigned '{task.title}' to you.",
            category="task_assigned",
            link=f"/tasks/{task.id}",
        )
    db.session.commit()
    flash(f"Assigned task '{task.title}' to {user.full_name}.", "success")
    return redirect(url_for("resources.index"))
