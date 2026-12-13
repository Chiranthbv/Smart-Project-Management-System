from datetime import date, datetime, timezone
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager

ROLE_ADMIN = "Admin"
ROLE_PM = "Project Manager"
ROLE_MEMBER = "Team Member"
VALID_ROLES = [ROLE_ADMIN, ROLE_PM, ROLE_MEMBER]

PROJECT_STATUSES = ["Planning", "Active", "On Hold", "Completed"]
TASK_STATUSES = ["To Do", "In Progress", "In Review", "Completed"]
PRIORITIES = ["Low", "Medium", "High", "Critical"]


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(32), nullable=False, default=ROLE_MEMBER)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    managed_projects = db.relationship(
        "Project",
        back_populates="manager",
        foreign_keys="Project.manager_id",
        cascade="all, delete-orphan",
    )
    project_memberships = db.relationship(
        "ProjectMember",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    assigned_tasks = db.relationship(
        "Task",
        back_populates="assignee",
        foreign_keys="Task.assigned_to_id",
    )
    notifications = db.relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="Notification.created_at.desc()",
    )

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self) -> bool:
        return self.role == ROLE_ADMIN

    @property
    def is_manager(self) -> bool:
        return self.role == ROLE_PM

    @property
    def is_member(self) -> bool:
        return self.role == ROLE_MEMBER

    def __repr__(self) -> str:
        return f"<User {self.username} ({self.role})>"


@login_manager.user_loader
def load_user(user_id: str):
    return db.session.get(User, int(user_id))


class Project(db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    manager_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(32), nullable=False, default="Planning")
    priority = db.Column(db.String(32), nullable=False, default="Medium")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    manager = db.relationship(
        "User", back_populates="managed_projects", foreign_keys=[manager_id]
    )
    members = db.relationship(
        "ProjectMember",
        back_populates="project",
        cascade="all, delete-orphan",
    )
    tasks = db.relationship(
        "Task",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="Task.due_date.asc()",
    )
    milestones = db.relationship(
        "Milestone",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="Milestone.due_date.asc()",
    )

    @property
    def total_tasks(self) -> int:
        return len(self.tasks)

    @property
    def completed_tasks(self) -> int:
        return sum(1 for t in self.tasks if t.status == "Completed")

    @property
    def progress(self) -> float:
        total = self.total_tasks
        if total == 0:
            return 0.0
        return round((self.completed_tasks / total) * 100, 1)

    @property
    def is_overdue(self) -> bool:
        return self.status != "Completed" and self.end_date < date.today()

    @property
    def member_users(self):
        return [pm.user for pm in self.members]

    def has_member(self, user_id: int) -> bool:
        return self.manager_id == user_id or any(
            pm.user_id == user_id for pm in self.members
        )

    def __repr__(self) -> str:
        return f"<Project {self.name}>"


class ProjectMember(db.Model):
    __tablename__ = "project_members"
    __table_args__ = (
        db.UniqueConstraint("project_id", "user_id", name="uq_project_member"),
    )

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(
        db.Integer, db.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    assigned_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    project = db.relationship("Project", back_populates="members")
    user = db.relationship("User", back_populates="project_memberships")


class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    project_id = db.Column(
        db.Integer, db.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    assigned_to_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    start_date = db.Column(db.Date, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    priority = db.Column(db.String(32), nullable=False, default="Medium")
    status = db.Column(db.String(32), nullable=False, default="To Do")
    estimated_effort = db.Column(db.Float, nullable=False, default=0.0)
    actual_effort = db.Column(db.Float, nullable=True)
    depends_on_id = db.Column(
        db.Integer, db.ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True
    )
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )

    project = db.relationship("Project", back_populates="tasks")
    assignee = db.relationship(
        "User", back_populates="assigned_tasks", foreign_keys=[assigned_to_id]
    )
    depends_on = db.relationship("Task", remote_side=[id], uselist=False)

    @property
    def duration_days(self) -> int:
        delta = (self.due_date - self.start_date).days + 1
        return max(delta, 1)

    @property
    def is_overdue(self) -> bool:
        return self.status != "Completed" and self.due_date < date.today()

    @property
    def is_upcoming(self) -> bool:
        if self.status == "Completed":
            return False
        days_left = (self.due_date - date.today()).days
        return 0 <= days_left <= 3

    def __repr__(self) -> str:
        return f"<Task {self.title} ({self.status})>"


class Milestone(db.Model):
    __tablename__ = "milestones"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(
        db.Integer, db.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    title = db.Column(db.String(150), nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    project = db.relationship("Project", back_populates="milestones")


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(40), nullable=False, default="info")
    link = db.Column(db.String(255), nullable=True)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship("User", back_populates="notifications")


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    action = db.Column(db.String(80), nullable=False)
    entity_type = db.Column(db.String(40), nullable=False)
    entity_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.String(300), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship("User")
