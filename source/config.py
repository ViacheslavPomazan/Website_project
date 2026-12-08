import os
from flask import Flask
from dotenv import load_dotenv
from flask_sqlalchemy import SQLAlchemy
from source.db_alchemy import DATABASE_URL
from source.settings import Base

load_dotenv()

# Конфігурація
DATABASE = "/tmp/flsite.db"
DEBUG = True
SECRET_KEY = os.getenv("SECRET_KEY")

app = Flask(__name__)
app.config.from_object(__name__)
# app.config['SECRET_KEY'] = 'c68310e032c7aa6aec8f5b01e475bb9b'
app.config.update(dict(DATABASE=os.path.join(app.root_path, 'flsite.db')))

app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}

db = SQLAlchemy(app, model_class=Base)
