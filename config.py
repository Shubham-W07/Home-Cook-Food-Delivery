import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or '3d6f45a5fc12445dbac2f59c3b6c7cb1'  # Use an environment variable if available
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///db.sqlite3'  # Use an environment variable or fallback to default
    SQLALCHEMY_TRACK_MODIFICATIONS = False
