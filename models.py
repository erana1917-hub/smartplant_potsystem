from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Plant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    species = db.Column(db.String(100))
    location = db.Column(db.String(100))
    image_url = db.Column(db.String(255))
    planting_date = db.Column(db.DateTime, default=datetime.utcnow)
    soil_moisture = db.Column(db.Float, default=0)
    light_level = db.Column(db.Float, default=0)
    temperature = db.Column(db.Float, default=0)
    humidity = db.Column(db.Float, default=0)
    last_watered = db.Column(db.DateTime)
    next_watering_date = db.Column(db.DateTime)
    care_instructions = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class SensorReading(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    plant_id = db.Column(db.Integer, db.ForeignKey('plant.id'), nullable=False)
    soil_moisture = db.Column(db.Float)
    light_level = db.Column(db.Float)
    temperature = db.Column(db.Float)
    humidity = db.Column(db.Float)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)


class WateringLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    plant_id = db.Column(db.Integer, db.ForeignKey('plant.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    method = db.Column(db.String(50), default="Manual")
