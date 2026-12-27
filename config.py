import os

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "plantcare-dev-key")
    SQLALCHEMY_DATABASE_URI = "sqlite:///plantcare.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False