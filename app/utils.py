from datetime import date
from functools import wraps
from flask import abort
from flask_login import current_user

from app.extensions import db
from app.models import ActivityLog, Notification, Project, ROLE_ADMIN, ROLE_PM, Task


def role_required(*roles):
    """Restrict route access to users with one of the specified roles."""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if current_user.role not in roles:
                abort(403)
            return f(*args, **kwargs)
        return wrapped
    return decorator


def get_accessible_projects_query(user):
    """Return a SQLAlchemy query of projects the user is allowed to view."""
    if user.is_admin:
        return Project.query
    if user.is_manager:
        return Project.query.filter(
            (Project.manager_id == user.id)
            | (Project.members.any(user_id=user.id))
        )
    return Project.query.filter(Project.members.any(user_id=user.id))


def can_manage_project(user, project: Project) -> bool:
    """Admin or the project's manager can edit/delete/manage the project."""
    return user.is_admin or (user.is_manager and project.manager_id == user.id)


def can_view_project(user, project: Project) -> bool:
    return user.is_admin or project.has_member(user.id)


def can_edit_task_full(user, task: Task) -> bool:
    """Admin or the project's manager can edit all task fields or delete."""
    return can_manage_project(user, task.project)


def can_update_task_status(user, task: Task) -> bool:
    """Admin, project manager, or the assigned team member can update status."""
    return can_manage_project(user, task.project) or task.assigned_to_id == user.id


def create_notification(
    user_id: int,
    title: str,
    message: str,
    category: str = "info",
    link: str | None = None,
    commit: bool = False,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        category=category,
        link=link,
    )
    db.session.add(notif)
    if commit:
        db.session.commit()
    return notif


def sync_deadline_notifications(user_id: int) -> None:
    """Generate unread notifications for upcoming/overdue tasks assigned to user_id if not already notified."""
    today = date.today()
    tasks = Task.query.filter(
        Task.assigned_to_id == user_id,
        Task.status != "Completed",
    ).all()

    existing_titles = {
        n.title
        for n in Notification.query.filter(
            Notification.user_id == user_id,
            Notification.category.in_(["task_overdue", "deadline_upcoming"]),
        ).all()
    }

    created = False
    for task in tasks:
        days_left = (task.due_date - today).days
        if days_left < 0:
            title = f"Overdue Task #{task.id}: {task.title}"
            if title not in existing_titles:
                create_notification(
                    user_id=user_id,
                    title=title,
                    message=f"Task '{task.title}' in project '{task.project.name}' was due on {task.due_date.strftime('%Y-%m-%d')}.",
                    category="task_overdue",
                    link=f"/tasks/{task.id}",
                )
                created = True
        elif 0 <= days_left <= 3:
            title = f"Upcoming Deadline #{task.id}: {task.title}"
            if title not in existing_titles:
                create_notification(
                    user_id=user_id,
                    title=title,
                    message=f"Task '{task.title}' in project '{task.project.name}' is due on {task.due_date.strftime('%Y-%m-%d')}.",
                    category="deadline_upcoming",
                    link=f"/tasks/{task.id}",
                )
                created = True

    if created:
        db.session.commit()


def log_activity(
    user_id: int | None,
    action: str,
    entity_type: str,
    entity_id: int | None,
    details: str,
    commit: bool = False,
) -> ActivityLog:
    entry = ActivityLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
    )
    db.session.add(entry)
    if commit:
        db.session.commit()
    return entry
