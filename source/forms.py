# Форми для сторінки "Зворотній зв'язок"
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, TextAreaField, EmailField
from wtforms.validators import DataRequired, Email, Length


class ContactForm(FlaskForm):
    username = StringField("Ім'я", validators=[
                           DataRequired(), Length(min=2, max=100)])
    email = EmailField("Електронна пошта (Email)", validators=[
        DataRequired(), Email(), Length(min=5)], render_kw={"placeholder": "example@mail.com"})
    message = TextAreaField("Повідомлення", validators=[
        DataRequired(), Length(min=10, max=2000)])
    submit = SubmitField("Відправити")
