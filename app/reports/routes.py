import csv
import io
from flask import Blueprint, Response, render_template
from flask_login import current_user, login_required

from app.models import Project, TASK_STATUSES, Task, User
from app.utils import get_accessible_projects_query

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


def _get_report_data(user):
    projects = get_accessible_projects_query(user).order_by(Project.name.asc()).all()
    project_ids = [p.id for p in projects]

    if user.is_admin:
        tasks = Task.query.order_by(Task.due_date.asc()).all()
    elif project_ids:
        tasks = Task.query.filter(Task.project_id.in_(project_ids)).order_by(Task.due_date.asc()).all()
    else:
        tasks = []

    task_status_counts = {
        s: sum(1 for t in tasks if t.status == s) for s in TASK_STATUSES
    }
    overdue_tasks = [t for t in tasks if t.is_overdue]

    users = User.query.order_by(User.full_name.asc()).all()
    workload_rows = []
    for u in users:
        u_tasks = [t for t in tasks if t.assigned_to_id == u.id]
        workload_rows.append(
            {
                "user": u,
                "total": len(u_tasks),
                "pending": sum(1 for t in u_tasks if t.status != "Completed"),
                "completed": sum(1 for t in u_tasks if t.status == "Completed"),
                "overdue": sum(1 for t in u_tasks if t.is_overdue),
            }
        )

    project_summaries = []
    for p in projects:
        p_tasks = p.tasks
        project_summaries.append(
            {
                "project": p,
                "total": len(p_tasks),
                "todo": sum(1 for t in p_tasks if t.status == "To Do"),
                "in_progress": sum(1 for t in p_tasks if t.status == "In Progress"),
                "in_review": sum(1 for t in p_tasks if t.status == "In Review"),
                "completed": sum(1 for t in p_tasks if t.status == "Completed"),
                "overdue": sum(1 for t in p_tasks if t.is_overdue),
                "progress": p.progress,
            }
        )

    return {
        "projects": projects,
        "tasks": tasks,
        "task_status_counts": task_status_counts,
        "overdue_tasks": overdue_tasks,
        "workload_rows": workload_rows,
        "project_summaries": project_summaries,
    }


@reports_bp.route("/")
@login_required
def index():
    data = _get_report_data(current_user)
    return render_template("reports/index.html", **data)


@reports_bp.route("/export/<string:report_type>")
@login_required
def export_csv(report_type: str):
    data = _get_report_data(current_user)
    output = io.StringIO()
    writer = csv.writer(output)

    if report_type == "projects":
        writer.writerow(
            ["Project ID", "Project Name", "Manager", "Status", "Priority", "Start Date", "End Date", "Total Tasks", "Completed Tasks", "Progress (%)"]
        )
        for row in data["project_summaries"]:
            p = row["project"]
            writer.writerow(
                [p.id, p.name, p.manager.full_name, p.status, p.priority, p.start_date, p.end_date, row["total"], row["completed"], row["progress"]]
            )
        filename = "project_completion_report.csv"
    elif report_type == "overdue":
        writer.writerow(
            ["Task ID", "Task Title", "Project", "Assigned To", "Priority", "Status", "Due Date"]
        )
        for t in data["overdue_tasks"]:
            writer.writerow(
                [t.id, t.title, t.project.name, t.assignee.full_name if t.assignee else "Unassigned", t.priority, t.status, t.due_date]
            )
        filename = "overdue_tasks_report.csv"
    elif report_type == "workload":
        writer.writerow(
            ["User ID", "Name", "Role", "Total Tasks", "Pending Tasks", "Completed Tasks", "Overdue Tasks"]
        )
        for row in data["workload_rows"]:
            u = row["user"]
            writer.writerow(
                [u.id, u.full_name, u.role, row["total"], row["pending"], row["completed"], row["overdue"]]
            )
        filename = "team_workload_report.csv"
    else:
        writer.writerow(
            ["Task ID", "Title", "Project", "Assigned To", "Status", "Priority", "Start Date", "Due Date", "Est. Effort (h)", "Actual Effort (h)"]
        )
        for t in data["tasks"]:
            writer.writerow(
                [t.id, t.title, t.project.name, t.assignee.full_name if t.assignee else "Unassigned", t.status, t.priority, t.start_date, t.due_date, t.estimated_effort, t.actual_effort or ""]
            )
        filename = "tasks_report.csv"

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
