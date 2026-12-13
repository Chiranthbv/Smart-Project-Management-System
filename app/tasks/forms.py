from flask_wtf import FlaskForm
from wtforms import (
    DateField,
    FloatField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Length, NumberRange, Optional, ValidationError

from app.models import PRIORITIES, TASK_STATUSES


class TaskForm(FlaskForm):
    title = StringField(
        "Task Title", validators=[DataRequired(), Length(min=2, max=150)]
    )
    description = TextAreaField("Description", validators=[Optional(), Length(max=2000)])
    project_id = SelectField("Project", coerce=int, validators=[DataRequired()])
    assigned_to_id = SelectField("Assign To", coerce=int, validators=[Optional()])
    start_date = DateField("Start Date", validators=[DataRequired()])
    due_date = DateField("Due Date", validators=[DataRequired()])
    priority = SelectField(
        "Priority",
        choices=[(p, p) for p in PRIORITIES],
        default="Medium",
        validators=[DataRequired()],
    )
    status = SelectField(
        "Status",
        choices=[(s, s) for s in TASK_STATUSES],
        default="To Do",
        validators=[DataRequired()],
    )
    estimated_effort = FloatField(
        "Estimated Effort (hours)",
        validators=[Optional(), NumberRange(min=0, max=5000)],
        default=0.0,
    )
    actual_effort = FloatField(
        "Actual Effort (hours)",
        validators=[Optional(), NumberRange(min=0, max=5000)],
    )
    depends_on_id = SelectField(
        "Depends On Task (optional)", coerce=int, validators=[Optional()]
    )
    submit = SubmitField("Save Task")

    def validate_due_date(self, field):
        if self.start_date.data and field.data and field.data < self.start_date.data:
            raise ValidationError("Due date cannot be earlier than start date.")


class MemberTaskUpdateForm(FlaskForm):
    status = SelectField(
        "Status",
        choices=[(s, s) for s in TASK_STATUSES],
        validators=[DataRequired()],
    )
    actual_effort = FloatField(
        "Actual Effort (hours)",
        validators=[Optional(), NumberRange(min=0, max=5000)],
    )
    submit = SubmitField("Update Progress")
