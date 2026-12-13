from datetime import date, timedelta
from flask import Blueprint, render_template
from flask_login import current_user, login_required

from app.models import Notification, Project, Task, User
from app.utils import get_accessible_projects_query, sync_deadline_notifications

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("/")
@login_required
def index():
    sync_deadline_notifications(current_user.id)

    projects = get_accessible_projects_query(current_user).order_by(Project.end_date.asc()).all()
    project_ids = [p.id for p in projects]

    if current_user.is_admin:
        tasks = Task.query.all()
    elif current_user.is_manager:
        tasks = Task.query.filter(Task.project_id.in_(project_ids)).all() if project_ids else []
    else:
        tasks = Task.query.filter(
            (Task.assigned_to_id == current_user.id)
            | (Task.project_id.in_(project_ids))
        ).all() if project_ids else Task.query.filter_by(assigned_to_id=current_user.id).all()

    today = date.today()
    upcoming_cutoff = today + timedelta(days=7)

    stats = {
        "total_projects": len(projects),
        "active_projects": sum(1 for p in projects if p.status == "Active"),
        "completed_projects": sum(1 for p in projects if p.status == "Completed"),
        "total_tasks": len(tasks),
        "pending_tasks": sum(1 for t in tasks if t.status == "To Do"),
        "in_progress_tasks": sum(1 for t in tasks if t.status in ("In Progress", "In Review")),
        "completed_tasks": sum(1 for t in tasks if t.status == "Completed"),
        "overdue_tasks": sum(1 for t in tasks if t.is_overdue),
        "upcoming_deadlines": sum(
            1 for t in tasks if t.status != "Completed" and today <= t.due_date <= upcoming_cutoff
        ),
    }

    # Chart data (100% derived from database records)
    task_status_counts = {
        "To Do": sum(1 for t in tasks if t.status == "To Do"),
        "In Progress": sum(1 for t in tasks if t.status == "In Progress"),
        "In Review": sum(1 for t in tasks if t.status == "In Review"),
        "Completed": sum(1 for t in tasks if t.status == "Completed"),
    }

    project_chart_labels = [p.name for p in projects[:8]]
    project_chart_progress = [p.progress for p in projects[:8]]

    # Team workload overview
    users = User.query.order_by(User.full_name.asc()).all()
    workload_list = []
    for u in users:
        u_tasks = [t for t in tasks if t.assigned_to_id == u.id]
        if u_tasks or current_user.is_admin or current_user.is_manager:
            active_count = sum(1 for t in u_tasks if t.status != "Completed")
            completed_count = sum(1 for t in u_tasks if t.status == "Completed")
            workload_list.append(
                {
                    "user": u,
                    "active": active_count,
                    "completed": completed_count,
                    "total": len(u_tasks),
                }
            )

    upcoming_tasks = sorted(
        [t for t in tasks if t.status != "Completed" and t.due_date >= today],
        key=lambda t: t.due_date,
    )[:6]

    overdue_task_list = sorted(
        [t for t in tasks if t.is_overdue],
        key=lambda t: t.due_date,
    )[:6]

    recent_activities = (
        Notification.query.filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(6)
        .all()
    )

    return render_template(
        "dashboard/index.html",
        stats=stats,
        projects=projects[:6],
        task_status_counts=task_status_counts,
        project_chart_labels=project_chart_labels,
        project_chart_progress=project_chart_progress,
        workload_list=workload_list[:6],
        upcoming_tasks=upcoming_tasks,
        overdue_task_list=overdue_task_list,
        recent_activities=recent_activities,
    )
