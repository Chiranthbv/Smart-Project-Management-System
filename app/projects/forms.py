from flask_wtf import FlaskForm
from wtforms import (
    DateField,
    SelectField,
    SelectMultipleField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Length, Optional, ValidationError

from app.models import PRIORITIES, PROJECT_STATUSES


class ProjectForm(FlaskForm):
    name = StringField(
        "Project Name", validators=[DataRequired(), Length(min=2, max=150)]
    )
    description = TextAreaField("Description", validators=[Optional(), Length(max=2000)])
    manager_id = SelectField("Project Manager", coerce=int, validators=[DataRequired()])
    start_date = DateField("Start Date", validators=[DataRequired()])
    end_date = DateField("End Date", validators=[DataRequired()])
    status = SelectField(
        "Status",
        choices=[(s, s) for s in PROJECT_STATUSES],
        default="Planning",
        validators=[DataRequired()],
    )
    priority = SelectField(
        "Priority",
        choices=[(p, p) for p in PRIORITIES],
        default="Medium",
        validators=[DataRequired()],
    )
    member_ids = SelectMultipleField(
        "Assigned Team Members", coerce=int, validators=[Optional()]
    )
    submit = SubmitField("Save Project")

    def validate_end_date(self, field):
        if self.start_date.data and field.data and field.data < self.start_date.data:
            raise ValidationError("End date cannot be earlier than start date.")


class MilestoneForm(FlaskForm):
    title = StringField(
        "Milestone Title", validators=[DataRequired(), Length(min=2, max=150)]
    )
    due_date = DateField("Due Date", validators=[DataRequired()])
    description = TextAreaField("Description", validators=[Optional(), Length(max=500)])
    submit = SubmitField("Add Milestone")
