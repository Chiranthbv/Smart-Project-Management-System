from datetime import date, timedelta
from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models import (
    Milestone,
    PRIORITIES,
    Project,
    ROLE_ADMIN,
    ROLE_PM,
    TASK_STATUSES,
    Task,
    User,
)
from app.tasks.forms import MemberTaskUpdateForm, TaskForm
from app.utils import (
    can_edit_task_full,
    can_manage_project,
    can_update_task_status,
    can_view_project,
    create_notification,
    get_accessible_projects_query,
    role_required,
)

tasks_bp = Blueprint("tasks", __name__, url_prefix="/tasks")


def _get_accessible_tasks_query(user):
    if user.is_admin:
        return Task.query
    projects = get_accessible_projects_query(user).all()
    project_ids = [p.id for p in projects]
    if user.is_manager:
        return Task.query.filter(Task.project_id.in_(project_ids)) if project_ids else Task.query.filter(False)
    return Task.query.filter(
        (Task.assigned_to_id == user.id)
        | (Task.project_id.in_(project_ids) if project_ids else False)
    )


def _populate_task_form_choices(form: TaskForm, exclude_task_id: int | None = None):
    if current_user.is_admin:
        projects = Project.query.order_by(Project.name.asc()).all()
    else:
        projects = Project.query.filter_by(manager_id=current_user.id).order_by(
            Project.name.asc()
        ).all()
    form.project_id.choices = [(p.id, p.name) for p in projects]

    users = User.query.order_by(User.full_name.asc()).all()
    form.assigned_to_id.choices = [(0, "-- Unassigned --")] + [
        (u.id, f"{u.full_name} ({u.role})") for u in users
    ]

    project_ids = [p.id for p in projects]
    dep_tasks = (
        Task.query.filter(Task.project_id.in_(project_ids))
        .order_by(Task.title.asc())
        .all()
        if project_ids
        else []
    )
    form.depends_on_id.choices = [(0, "-- None --")] + [
        (t.id, f"{t.project.name}: {t.title}")
        for t in dep_tasks
        if t.id != exclude_task_id
    ]


@tasks_bp.route("/")
@login_required
def list_tasks():
    search = request.args.get("q", "").strip()
    project_filter = request.args.get("project_id", type=int)
    member_filter = request.args.get("member_id", type=int)
    status_filter = request.args.get("status", "").strip()
    priority_filter = request.args.get("priority", "").strip()
    due_filter = request.args.get("due", "").strip()

    query = _get_accessible_tasks_query(current_user)
    if search:
        like_pat = f"%{search}%"
        query = query.filter(
            (Task.title.ilike(like_pat)) | (Task.description.ilike(like_pat))
        )
    if project_filter:
        query = query.filter(Task.project_id == project_filter)
    if member_filter:
        query = query.filter(Task.assigned_to_id == member_filter)
    if status_filter in TASK_STATUSES:
        query = query.filter(Task.status == status_filter)
    if priority_filter in PRIORITIES:
        query = query.filter(Task.priority == priority_filter)

    tasks = query.order_by(Task.due_date.asc()).all()

    if due_filter == "overdue":
        tasks = [t for t in tasks if t.is_overdue]
    elif due_filter == "upcoming":
        tasks = [t for t in tasks if t.is_upcoming]

    projects = get_accessible_projects_query(current_user).order_by(Project.name.asc()).all()
    users = User.query.order_by(User.full_name.asc()).all()

    return render_template(
        "tasks/list.html",
        tasks=tasks,
        projects=projects,
        users=users,
        statuses=TASK_STATUSES,
        priorities=PRIORITIES,
        search=search,
        project_filter=project_filter,
        member_filter=member_filter,
        status_filter=status_filter,
        priority_filter=priority_filter,
        due_filter=due_filter,
    )


@tasks_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required(ROLE_ADMIN, ROLE_PM)
def create_task():
    form = TaskForm()
    _populate_task_form_choices(form)

    if not form.project_id.choices:
        flash("Create a project before adding tasks.", "warning")
        return redirect(url_for("projects.create_project"))

    if request.method == "GET":
        preselected_project = request.args.get("project_id", type=int)
        if preselected_project:
            form.project_id.data = preselected_project

    if form.validate_on_submit():
        project = db.session.get(Project, form.project_id.data)
        if not project or not can_manage_project(current_user, project):
            abort(403)

        assigned_id = form.assigned_to_id.data if form.assigned_to_id.data else None
        depends_id = form.depends_on_id.data if form.depends_on_id.data else None

        task = Task(
            title=form.title.data.strip(),
            description=form.description.data.strip() if form.description.data else "",
            project_id=project.id,
            assigned_to_id=assigned_id,
            start_date=form.start_date.data,
            due_date=form.due_date.data,
            priority=form.priority.data,
            status=form.status.data,
            estimated_effort=form.estimated_effort.data or 0.0,
            actual_effort=form.actual_effort.data,
            depends_on_id=depends_id,
        )
        db.session.add(task)
        db.session.flush()

        if assigned_id and assigned_id != current_user.id:
            create_notification(
                user_id=assigned_id,
                title=f"New Task Assigned: {task.title}",
                message=f"You were assigned '{task.title}' in '{project.name}' (Due: {task.due_date.strftime('%Y-%m-%d')}).",
                category="task_assigned",
                link=f"/tasks/{task.id}",
            )

        db.session.commit()
        flash(f"Task '{task.title}' created successfully.", "success")
        return redirect(url_for("tasks.detail_task", task_id=task.id))

    return render_template("tasks/form.html", form=form, title="Create Task", task=None)


@tasks_bp.route("/<int:task_id>", methods=["GET", "POST"])
@login_required
def detail_task(task_id: int):
    task = db.session.get(Task, task_id)
    if not task:
        abort(404)
    if not can_view_project(current_user, task.project) and task.assigned_to_id != current_user.id:
        abort(403)

    can_edit_full = can_edit_task_full(current_user, task)
    can_update = can_update_task_status(current_user, task)

    member_form = MemberTaskUpdateForm(obj=task)
    if request.method == "POST" and can_update:
        if member_form.validate_on_submit():
            old_status = task.status
            task.status = member_form.status.data
            task.actual_effort = member_form.actual_effort.data
            if old_status != task.status and task.project.manager_id != current_user.id:
                create_notification(
                    user_id=task.project.manager_id,
                    title=f"Task Status Updated: {task.title}",
                    message=f"{current_user.full_name} changed '{task.title}' from {old_status} to {task.status}.",
                    category="status_updated",
                    link=f"/tasks/{task.id}",
                )
            db.session.commit()
            flash("Task status updated.", "success")
            return redirect(url_for("tasks.detail_task", task_id=task.id))

    return render_template(
        "tasks/detail.html",
        task=task,
        member_form=member_form,
        can_edit_full=can_edit_full,
        can_update=can_update,
    )


@tasks_bp.route("/<int:task_id>/edit", methods=["GET", "POST"])
@login_required
def edit_task(task_id: int):
    task = db.session.get(Task, task_id)
    if not task:
        abort(404)
    if not can_edit_task_full(current_user, task):
        abort(403)

    form = TaskForm(obj=task)
    _populate_task_form_choices(form, exclude_task_id=task.id)

    if request.method == "GET":
        form.assigned_to_id.data = task.assigned_to_id or 0
        form.depends_on_id.data = task.depends_on_id or 0

    if form.validate_on_submit():
        project = db.session.get(Project, form.project_id.data)
        if not project or not can_manage_project(current_user, project):
            abort(403)

        old_assignee = task.assigned_to_id
        old_status = task.status
        new_assignee = form.assigned_to_id.data if form.assigned_to_id.data else None
        depends_id = form.depends_on_id.data if form.depends_on_id.data else None

        task.title = form.title.data.strip()
        task.description = form.description.data.strip() if form.description.data else ""
        task.project_id = project.id
        task.assigned_to_id = new_assignee
        task.start_date = form.start_date.data
        task.due_date = form.due_date.data
        task.priority = form.priority.data
        task.status = form.status.data
        task.estimated_effort = form.estimated_effort.data or 0.0
        task.actual_effort = form.actual_effort.data
        task.depends_on_id = depends_id

        if new_assignee and new_assignee != old_assignee and new_assignee != current_user.id:
            create_notification(
                user_id=new_assignee,
                title=f"New Task Assigned: {task.title}",
                message=f"You were assigned '{task.title}' in '{project.name}'.",
                category="task_assigned",
                link=f"/tasks/{task.id}",
            )
        if task.status != old_status and new_assignee and new_assignee != current_user.id:
            create_notification(
                user_id=new_assignee,
                title=f"Task Status Updated: {task.title}",
                message=f"Status of '{task.title}' changed to {task.status}.",
                category="status_updated",
                link=f"/tasks/{task.id}",
            )

        db.session.commit()
        flash(f"Task '{task.title}' updated.", "success")
        return redirect(url_for("tasks.detail_task", task_id=task.id))

    return render_template("tasks/form.html", form=form, title="Edit Task", task=task)


@tasks_bp.route("/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_task(task_id: int):
    task = db.session.get(Task, task_id)
    if not task:
        abort(404)
    if not can_edit_task_full(current_user, task):
        abort(403)

    title = task.title
    db.session.delete(task)
    db.session.commit()
    flash(f"Task '{title}' deleted.", "success")
    return redirect(url_for("tasks.list_tasks"))


@tasks_bp.route("/<int:task_id>/status", methods=["POST"])
@login_required
def update_status(task_id: int):
    task = db.session.get(Task, task_id)
    if not task:
        if request.is_json:
            return jsonify({"error": "Task not found"}), 404
        abort(404)

    if not can_update_task_status(current_user, task):
        if request.is_json:
            return jsonify({"error": "Forbidden"}), 403
        abort(403)

    new_status = (
        request.json.get("status") if request.is_json else request.form.get("status")
    )
    if new_status not in TASK_STATUSES:
        if request.is_json:
            return jsonify({"error": "Invalid status"}), 400
        flash("Invalid status.", "danger")
        return redirect(request.referrer or url_for("tasks.kanban"))

    old_status = task.status
    task.status = new_status
    if old_status != new_status and task.project.manager_id != current_user.id:
        create_notification(
            user_id=task.project.manager_id,
            title=f"Task Status Updated: {task.title}",
            message=f"{current_user.full_name} moved '{task.title}' to {new_status}.",
            category="status_updated",
            link=f"/tasks/{task.id}",
        )
    db.session.commit()

    if request.is_json:
        return jsonify(
            {
                "ok": True,
                "task_id": task.id,
                "status": task.status,
                "project_progress": task.project.progress,
            }
        )
    flash(f"Moved '{task.title}' to {new_status}.", "success")
    return redirect(request.referrer or url_for("tasks.kanban"))


@tasks_bp.route("/kanban")
@login_required
def kanban():
    project_filter = request.args.get("project_id", type=int)
    query = _get_accessible_tasks_query(current_user)
    if project_filter:
        query = query.filter(Task.project_id == project_filter)

    tasks = query.order_by(Task.due_date.asc()).all()
    columns = {status: [] for status in TASK_STATUSES}
    for t in tasks:
        if t.status in columns:
            columns[t.status].append(t)

    projects = get_accessible_projects_query(current_user).order_by(Project.name.asc()).all()
    return render_template(
        "tasks/kanban.html",
        columns=columns,
        statuses=TASK_STATUSES,
        projects=projects,
        project_filter=project_filter,
        can_update_fn=lambda t: can_update_task_status(current_user, t),
    )


@tasks_bp.route("/gantt")
@login_required
def gantt():
    project_filter = request.args.get("project_id", type=int)
    query = _get_accessible_tasks_query(current_user)
    if project_filter:
        query = query.filter(Task.project_id == project_filter)

    tasks = query.order_by(Task.start_date.asc(), Task.due_date.asc()).all()
    projects = get_accessible_projects_query(current_user).order_by(Project.name.asc()).all()

    milestones_q = Milestone.query
    if project_filter:
        milestones_q = milestones_q.filter(Milestone.project_id == project_filter)
    elif projects:
        milestones_q = milestones_q.filter(
            Milestone.project_id.in_([p.id for p in projects])
        )
    else:
        milestones_q = milestones_q.filter(False)
    milestones = milestones_q.order_by(Milestone.due_date.asc()).all()

    today = date.today()
    all_dates = []
    for t in tasks:
        all_dates.extend([t.start_date, t.due_date])
    for m in milestones:
        all_dates.append(m.due_date)

    if all_dates:
        min_date = min(all_dates) - timedelta(days=2)
        max_date = max(all_dates) + timedelta(days=2)
    else:
        min_date = today - timedelta(days=7)
        max_date = today + timedelta(days=14)

    total_days = max((max_date - min_date).days + 1, 1)
    today_offset_pct = None
    if min_date <= today <= max_date:
        today_offset_pct = round(((today - min_date).days / total_days) * 100, 2)

    gantt_items = []
    for t in tasks:
        left_pct = round(((t.start_date - min_date).days / total_days) * 100, 2)
        width_pct = round((t.duration_days / total_days) * 100, 2)
        gantt_items.append(
            {
                "task": t,
                "left_pct": max(left_pct, 0),
                "width_pct": max(width_pct, 2.5),
            }
        )

    milestone_items = []
    for m in milestones:
        pos_pct = round(((m.due_date - min_date).days / total_days) * 100, 2)
        milestone_items.append({"milestone": m, "pos_pct": max(min(pos_pct, 99), 0)})

    return render_template(
        "tasks/gantt.html",
        gantt_items=gantt_items,
        milestone_items=milestone_items,
        projects=projects,
        project_filter=project_filter,
        min_date=min_date,
        max_date=max_date,
        total_days=total_days,
        today=today,
        today_offset_pct=today_offset_pct,
    )
