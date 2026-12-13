# Smart Project Management System

## 1. Introduction
The **Smart Project Management System (SmartPM)** is a full-stack web application built with Python, Flask, SQLAlchemy, SQLite, and Bootstrap 5 for the Software Engineering and Project Management (ABL 1 & ABL 2) micro-project. It provides a centralized, role-based platform for planning projects, assigning tasks, tracking progress, visualizing timelines, and analyzing team workload.

## 2. Problem Statement
Software teams and student project groups often rely on scattered spreadsheets, chat messages, and manual status updates to track deliverables. This leads to missed deadlines, unclear task ownership, poor visibility into project progress, and unbalanced team workloads.

## 3. Objectives
- Centralize project, task, milestone, and team member management in one web application.
- Enforce role-based access control (Admin, Project Manager, Team Member).
- Automate project completion percentage calculation from real task statuses.
- Provide interactive Kanban boards and Gantt chart timeline visualizations.
- Alert users about upcoming and overdue deadlines through in-app notifications.
- Generate real-time analytics and downloadable CSV reports.

## 4. Main Features
- **Authentication & RBAC:** Secure registration, login, logout, Werkzeug password hashing, CSRF protection, profile management, and Admin user management.
- **Live Dashboard:** Real-time statistics cards, Chart.js project progress bar chart, task status distribution doughnut chart, upcoming deadlines, overdue tasks, and team workload overview.
- **Project Management:** Full CRUD, search & filter by status/priority, member assignment, milestone tracking, date validation, and automatic cascading deletes.
- **Task Management:** Full CRUD, effort estimation/tracking, task dependencies, search & multi-filter, authorization guards.
- **Kanban Board:** Four-column board (`To Do`, `In Progress`, `In Review`, `Completed`) with drag-and-drop and dropdown status controls persisted to SQLite.
- **Gantt Chart:** Timeline visualization with task duration, today marker, overdue highlighting, dependency labels, and milestones.
- **Resource Allocation:** Team workload table with pending/completed counts, overload warnings (`4+` active tasks), and quick assignment tools.
- **In-App Notifications:** Automatic alerts for task assignments, project assignments, status updates, upcoming deadlines, and overdue tasks.
- **Reports & Analytics:** Interactive charts, project-wise task summaries, overdue task report, and CSV exports.

## 5. Technology Stack
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5.3, Bootstrap Icons, Chart.js
- **Backend:** Python 3, Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, WTForms, Gunicorn
- **Database:** SQLite with SQLAlchemy ORM
- **Testing & DevOps:** Pytest, Git/GitHub, Jenkins (`Jenkinsfile`), Docker & Docker Compose, Kubernetes (`k8s/`)

## 6. System Architecture
SmartPM follows a modular **MVC / Blueprint** architecture:
- **Presentation Layer:** Jinja2 templates (`app/templates/`), Bootstrap 5, custom CSS/JS (`app/static/`).
- **Application Layer:** Flask Blueprints (`auth`, `dashboard`, `projects`, `tasks`, `resources`, `reports`, `notifications`) with role-based decorators and WTForms validation.
- **Data Access Layer:** SQLAlchemy ORM models (`app/models.py`) connected to SQLite (`instance/spms.db`).

## 7. Database Structure
- `users`: `id`, `username` (unique), `email` (unique), `full_name`, `password_hash`, `role`, `created_at`
- `projects`: `id`, `name`, `description`, `manager_id` (FK -> `users.id`), `start_date`, `end_date`, `status`, `priority`, `created_at`
- `project_members`: `id`, `project_id` (FK -> `projects.id`), `user_id` (FK -> `users.id`), `assigned_at` (unique `(project_id, user_id)`)
- `tasks`: `id`, `title`, `description`, `project_id` (FK -> `projects.id`), `assigned_to_id` (FK -> `users.id`), `start_date`, `due_date`, `priority`, `status`, `estimated_effort`, `actual_effort`, `depends_on_id` (FK -> `tasks.id`), `created_at`, `updated_at`
- `milestones`: `id`, `project_id` (FK -> `projects.id`), `title`, `due_date`, `description`, `created_at`
- `notifications`: `id`, `user_id` (FK -> `users.id`), `title`, `message`, `category`, `link`, `is_read`, `created_at`

## 8. Project Folder Structure
```text
e:\spm_projectmanage\
├── app/
│   ├── __init__.py
│   ├── extensions.py
│   ├── models.py
│   ├── seed.py
│   ├── utils.py
│   ├── auth/
│   ├── dashboard/
│   ├── projects/
│   ├── tasks/
│   ├── resources/
│   ├── reports/
│   ├── notifications/
│   ├── templates/
│   └── static/
├── tests/
├── instance/
├── k8s/
│   ├── deployment.yaml
│   └── service.yaml
├── config.py
├── run.py
├── requirements.txt
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── Jenkinsfile
└── README.md
```

## 9. Installation Instructions
```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux/macOS:
# source .venv/bin/activate

pip install -r requirements.txt
```

## 10. Environment Setup
Copy `.env.example` to `.env` and set a strong `SECRET_KEY`:
```bash
cp .env.example .env
```

## 11. How to Run Locally
```bash
flask --app run.py init-db
flask --app run.py seed-db
python run.py
```
Open `http://127.0.0.1:5000` in your browser.

## 12. Demo Account Creation Instructions
Running `flask --app run.py seed-db` creates development demo accounts using environment variables (or development defaults in `app/seed.py`):
- **Admin:** `admin` / `Admin@123` (or `DEMO_ADMIN_PASSWORD`)
- **Project Manager:** `priya.pm` / `Manager@123` (or `DEMO_PM_PASSWORD`)
- **Team Member:** `ananya.dev` / `Member@123` (or `DEMO_MEMBER_PASSWORD`)

> **Security Note:** Change demo passwords or override them via `.env` before deploying to any shared environment.

## 13. Testing Instructions
Run the automated Pytest suite (uses an isolated in-memory SQLite database):
```bash
pytest -v
```

## 14. GitHub Workflow (ABL 1)
```bash
git init
git add .
git commit -m "Initial commit: Smart Project Management System"
git branch -M main
git checkout -b feature/task-module
# After changes:
git add .
git commit -m "Implement task module and tests"
git push -u origin main
```

## 15. Docker Instructions
Build and run with Docker:
```bash
docker build -t smart-project-management-system:latest .
docker run -d -p 5000:5000 -e SECRET_KEY=your-secret-key -v spms_data:/app/instance --name smart-pm smart-project-management-system:latest
```
Or using Docker Compose:
```bash
docker compose up --build -d
```

## 16. Jenkins CI/CD Instructions
1. Create a **Pipeline** job in Jenkins pointing to your Git repository.
2. Jenkins will automatically read `Jenkinsfile` to:
   - Checkout code
   - Create a Python virtual environment and install `requirements.txt`
   - Execute `pytest -v`
   - Build the Docker image (when Docker is installed on the Jenkins agent)

## 17. Kubernetes Deployment Instructions
1. Build and tag the image (push to a registry if using a remote cluster):
   ```bash
   docker build -t smart-project-management-system:latest .
   ```
2. Create a secret for `SECRET_KEY` (recommended):
   ```bash
   kubectl create secret generic smart-pm-secrets --from-literal=secret-key=your-strong-secret
   ```
3. Apply manifests:
   ```bash
   kubectl apply -f k8s/deployment.yaml
   kubectl apply -f k8s/service.yaml
   ```
4. Access the service via NodePort `30080` or `kubectl port-forward svc/smart-pm-service 5000:80`.

## 18. Limitations
- SQLite is intended for single-instance / academic deployments; multi-replica production scaling requires PostgreSQL/MySQL.
- Notifications are in-app only (email/SMS/push gateways are not configured).

## 19. Future Enhancements
- PostgreSQL migration with Alembic/Flask-Migrate.
- Real-time WebSocket updates for Kanban board.
- Email/Slack deadline reminders.
- File attachments and task comments.

## 20. Responsible AI Usage
AI assistance was used to accelerate architecture design, boilerplate generation, UI layout, test case drafting, and documentation. All generated code, database relationships, security controls (CSRF, password hashing, RBAC), and test cases were reviewed, executed, and verified locally to ensure correctness and safety.
## Development Workflow

This project follows a structured development workflow using Git and GitHub.

- Main branch: Stable project version.
- Development branch: Used for ongoing development.
- Changes are committed and reviewed before merging into main.