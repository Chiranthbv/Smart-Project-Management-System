from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.models import (
    Milestone,
    PRIORITIES,
    PROJECT_STATUSES,
    Project,
    ProjectMember,
    ROLE_ADMIN,
    ROLE_PM,
    User,
)
from app.projects.forms import MilestoneForm, ProjectForm
from app.utils import (
    can_manage_project,
    can_view_project,
    create_notification,
    get_accessible_projects_query,
    role_required,
)

projects_bp = Blueprint("projects", __name__, url_prefix="/projects")


def _populate_project_form_choices(form: ProjectForm):
    managers = User.query.filter(User.role.in_([ROLE_ADMIN, ROLE_PM])).order_by(
        User.full_name.asc()
    ).all()
    form.manager_id.choices = [(u.id, f"{u.full_name} ({u.role})") for u in managers]

    all_users = User.query.order_by(User.full_name.asc()).all()
    form.member_ids.choices = [(u.id, f"{u.full_name} ({u.role})") for u in all_users]


@projects_bp.route("/")
@login_required
def list_projects():
    search = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "").strip()
    priority_filter = request.args.get("priority", "").strip()

    query = get_accessible_projects_query(current_user)
    if search:
        like_pat = f"%{search}%"
        query = query.filter(
            (Project.name.ilike(like_pat)) | (Project.description.ilike(like_pat))
        )
    if status_filter in PROJECT_STATUSES:
        query = query.filter(Project.status == status_filter)
    if priority_filter in PRIORITIES:
        query = query.filter(Project.priority == priority_filter)

    projects = query.order_by(Project.created_at.desc()).all()
    return render_template(
        "projects/list.html",
        projects=projects,
        statuses=PROJECT_STATUSES,
        priorities=PRIORITIES,
        search=search,
        status_filter=status_filter,
        priority_filter=priority_filter,
    )


@projects_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required(ROLE_ADMIN, ROLE_PM)
def create_project():
    form = ProjectForm()
    _populate_project_form_choices(form)

    if request.method == "GET":
        form.manager_id.data = current_user.id

    if form.validate_on_submit():
        manager_id = (
            form.manager_id.data if current_user.is_admin else current_user.id
        )
        project = Project(
            name=form.name.data.strip(),
            description=form.description.data.strip() if form.description.data else "",
            manager_id=manager_id,
            start_date=form.start_date.data,
            end_date=form.end_date.data,
            status=form.status.data,
            priority=form.priority.data,
        )
        db.session.add(project)
        db.session.flush()

        for uid in set(form.member_ids.data or []):
            db.session.add(ProjectMember(project_id=project.id, user_id=uid))
            if uid != current_user.id:
                create_notification(
                    user_id=uid,
                    title=f"Assigned to Project: {project.name}",
                    message=f"{current_user.full_name} added you to project '{project.name}'.",
                    category="project_assigned",
                    link=f"/projects/{project.id}",
                )

        db.session.commit()
        flash(f"Project '{project.name}' created successfully.", "success")
        return redirect(url_for("projects.detail_project", project_id=project.id))

    return render_template(
        "projects/form.html", form=form, title="Create Project", project=None
    )


@projects_bp.route("/<int:project_id>")
@login_required
def detail_project(project_id: int):
    project = db.session.get(Project, project_id)
    if not project:
        abort(404)
    if not can_view_project(current_user, project):
        abort(403)

    milestone_form = MilestoneForm()
    return render_template(
        "projects/detail.html",
        project=project,
        milestone_form=milestone_form,
        can_manage=can_manage_project(current_user, project),
    )


@projects_bp.route("/<int:project_id>/edit", methods=["GET", "POST"])
@login_required
def edit_project(project_id: int):
    project = db.session.get(Project, project_id)
    if not project:
        abort(404)
    if not can_manage_project(current_user, project):
        abort(403)

    form = ProjectForm(obj=project)
    _populate_project_form_choices(form)

    if request.method == "GET":
        form.member_ids.data = [pm.user_id for pm in project.members]

    if form.validate_on_submit():
        project.name = form.name.data.strip()
        project.description = (
            form.description.data.strip() if form.description.data else ""
        )
        if current_user.is_admin:
            project.manager_id = form.manager_id.data
        project.start_date = form.start_date.data
        project.end_date = form.end_date.data
        project.status = form.status.data
        project.priority = form.priority.data

        old_member_ids = {pm.user_id for pm in project.members}
        new_member_ids = set(form.member_ids.data or [])

        # Update memberships
        ProjectMember.query.filter_by(project_id=project.id).delete()
        for uid in new_member_ids:
            db.session.add(ProjectMember(project_id=project.id, user_id=uid))
            if uid not in old_member_ids and uid != current_user.id:
                create_notification(
                    user_id=uid,
                    title=f"Assigned to Project: {project.name}",
                    message=f"{current_user.full_name} added you to project '{project.name}'.",
                    category="project_assigned",
                    link=f"/projects/{project.id}",
                )

        db.session.commit()
        flash(f"Project '{project.name}' updated successfully.", "success")
        return redirect(url_for("projects.detail_project", project_id=project.id))

    return render_template(
        "projects/form.html", form=form, title="Edit Project", project=project
    )


@projects_bp.route("/<int:project_id>/delete", methods=["POST"])
@login_required
def delete_project(project_id: int):
    project = db.session.get(Project, project_id)
    if not project:
        abort(404)
    if not can_manage_project(current_user, project):
        abort(403)

    name = project.name
    db.session.delete(project)
    db.session.commit()
    flash(f"Project '{name}' and all its tasks were deleted.", "success")
    return redirect(url_for("projects.list_projects"))


@projects_bp.route("/<int:project_id>/milestones", methods=["POST"])
@login_required
def add_milestone(project_id: int):
    project = db.session.get(Project, project_id)
    if not project:
        abort(404)
    if not can_manage_project(current_user, project):
        abort(403)

    form = MilestoneForm()
    if form.validate_on_submit():
        ms = Milestone(
            project_id=project.id,
            title=form.title.data.strip(),
            due_date=form.due_date.data,
            description=form.description.data.strip() if form.description.data else "",
        )
        db.session.add(ms)
        db.session.commit()
        flash(f"Milestone '{ms.title}' added.", "success")
    else:
        flash("Please provide a valid milestone title and due date.", "danger")
    return redirect(url_for("projects.detail_project", project_id=project.id))


@projects_bp.route("/<int:project_id>/milestones/<int:milestone_id>/delete", methods=["POST"])
@login_required
def delete_milestone(project_id: int, milestone_id: int):
    project = db.session.get(Project, project_id)
    if not project:
        abort(404)
    if not can_manage_project(current_user, project):
        abort(403)

    ms = db.session.get(Milestone, milestone_id)
    if ms and ms.project_id == project.id:
        db.session.delete(ms)
        db.session.commit()
        flash("Milestone removed.", "success")
    return redirect(url_for("projects.detail_project", project_id=project.id))
