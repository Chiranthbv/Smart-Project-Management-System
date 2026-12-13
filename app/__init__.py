import os
import click
from flask import Flask, render_template
from flask_login import current_user

from config import Config
from app.extensions import csrf, db, login_manager


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    # Ensure instance directory exists for SQLite persistence
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Register blueprints
    from app.auth.routes import auth_bp
    from app.dashboard.routes import dashboard_bp
    from app.projects.routes import projects_bp
    from app.tasks.routes import tasks_bp
    from app.resources.routes import resources_bp
    from app.reports.routes import reports_bp
    from app.notifications.routes import notifications_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(projects_bp)
    app.register_blueprint(tasks_bp)
    app.register_blueprint(resources_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(notifications_bp)

    @app.context_processor
    def inject_globals():
        unread_count = 0
        recent_notifications = []
        if current_user.is_authenticated:
            from app.models import Notification

            unread_count = Notification.query.filter_by(
                user_id=current_user.id, is_read=False
            ).count()
            recent_notifications = (
                Notification.query.filter_by(user_id=current_user.id)
                .order_by(Notification.created_at.desc())
                .limit(5)
                .all()
            )
        return {
            "unread_notification_count": unread_count,
            "recent_notifications": recent_notifications,
        }

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/500.html"), 500

    @app.route("/health")
    def health():
        return {"status": "ok"}, 200

    @app.cli.command("init-db")
    def init_db_command():
        """Create database tables."""
        db.create_all()
        click.echo("Initialized the database.")

    @app.cli.command("seed-db")
    def seed_db_command():
        """Seed the database with demo accounts and sample data."""
        from app.seed import seed_demo_data

        db.create_all()
        if seed_demo_data():
            click.echo("Demo data seeded successfully.")
        else:
            click.echo("Database already contains data. Skipped seeding.")

    with app.app_context():
        db.create_all()

    return app
