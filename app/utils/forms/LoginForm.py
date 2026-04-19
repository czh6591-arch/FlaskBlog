"""
This file contains class that are used to create LoginForm for the application.
"""

from wtforms import (
    Form,
    PasswordField,
    StringField,
    validators,
)


class LoginForm(Form):
    """
    This class creates a form for logging in.
    """

    email = StringField(
        "Email",
        [validators.Length(min=3, max=100), validators.InputRequired()],
    )

    password = PasswordField(
        "Password",
        [validators.Length(min=5), validators.InputRequired()],
    )
