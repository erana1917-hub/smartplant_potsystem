from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Plant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    species = db.Column(db.String(100))
    location = db.Column(db.String(100))
    soil_moisture = db.Column(db.Float, default=0)
    light_level = db.Column(db.Float, default=0)
    temperature = db.Column(db.Float, default=0)
    humidity = db.Column(db.Float, default=0)
    last_watered = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)