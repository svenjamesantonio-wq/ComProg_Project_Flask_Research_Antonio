from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import InputRequired, Email, Length, Optional

class RegisterForm(FlaskForm):
    email = StringField('Email', validators=[InputRequired(), Email()])
    password = PasswordField('Password', validators=[InputRequired(), Length(min=4)])
    submit = SubmitField('Register')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[InputRequired(), Email()])
    password = PasswordField('Password', validators=[InputRequired()])
    submit = SubmitField('Login')

class ProfileForm(FlaskForm):
    display_name = StringField('Display Name', validators=[Optional(), Length(max=120)])
    profile_pic = FileField(
        'Profile Picture (.jpg, .jpeg, .png)',
        validators=[
            Optional(),
            FileAllowed(['jpg', 'jpeg', 'png'], 'Only .jpg, .jpeg, and .png formats are allowed.')
        ]
    )
    submit = SubmitField('Update Profile')