from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, BooleanField, FloatField, TextAreaField, FileField
from wtforms.validators import DataRequired, Email, EqualTo, ValidationError, NumberRange
from flask_wtf.file import FileAllowed  # Import for file validation
from models import User  # Import the User model

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])

    is_cook = BooleanField('Register as Cook')
    is_delivery_personnel = BooleanField('Register as Delivery Personnel')
    
    submit = SubmitField('Sign Up')

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('That username is taken. Please choose a different one.')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('That email is already in use. Please choose a different one.')


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class DishForm(FlaskForm):
    name = StringField('Dish Name', validators=[DataRequired()])
    description = TextAreaField('Dish Description', validators=[DataRequired()])
    price = FloatField('Price', validators=[DataRequired()])

    # Image field with validation for file types (JPG, PNG, JPEG)
    image = FileField('Dish Image', validators=[FileAllowed(['jpg', 'png', 'jpeg'], 'Images only!')])

    submit = SubmitField('Add Dish')
