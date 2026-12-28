
from flask import Flask, render_template, jsonify,redirect,request
from config import Config
from models import db, Plant
import requests

app = Flask(__name__)

# Database configuration
app.config.from_object(Config)
db.init_app(app)

# Create database tables
with app.app_context():
    db.create_all()


@app.route("/")
def home():
    return redirect("/dashboard")


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


# Existing simulated sensor API
@app.route("/api/readings")
def readings():

    sensor_data = {
        "soil_moisture": 42,
        "light": 650,
        "temperature": 28,
        "humidity": 60
    }

    return jsonify(sensor_data)


# Get all plants and add new plants
@app.route("/api/plants", methods=["GET", "POST"])
def plants():

    if request.method == "GET":

        all_plants = Plant.query.all()

        plant_list = []

        for plant in all_plants:
            plant_list.append({
                "id": plant.id,
                "name": plant.name,
                "species": plant.species,
                "location": plant.location
            })

        return jsonify(plant_list)

    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()

    if not name:
        return jsonify({"error": "Plant name is required"}), 400

    new_plant = Plant(
        name=name,
        species=data.get("species"),
        location=data.get("location")
    )

    db.session.add(new_plant)
    db.session.commit()

    return jsonify({
        "message": "Plant added successfully!",
        "id": new_plant.id
    }), 201
# Edit plant
@app.route("/api/plants/<int:plant_id>", methods=["PUT"])
def edit_plant(plant_id):

    plant = db.session.get(Plant, plant_id)

    if not plant:
        return jsonify({"error": "Plant not found"}), 404

    data = request.get_json(silent=True) or {}

    if "name" in data:
        name = data["name"].strip()

        if not name:
            return jsonify({"error": "Plant name cannot be empty"}), 400

        plant.name = name

    if "species" in data:
        plant.species = data["species"]

    if "location" in data:
        plant.location = data["location"]

    db.session.commit()

    return jsonify({"message": "Plant updated successfully!"})


# Delete plant
@app.route("/api/plants/<int:plant_id>", methods=["DELETE"])
def delete_plant(plant_id):

    plant = db.session.get(Plant, plant_id)

    if not plant:
        return jsonify({"error": "Plant not found"}), 404

    db.session.delete(plant)
    db.session.commit()

    return jsonify({"message": "Plant deleted successfully!"})

# Live Weather API
@app.route("/api/weather")
def weather():

    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": 30.9010,
        "longitude": 75.8573,
        "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m",
        "timezone": "Asia/Kolkata"
    }

    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()

        weather_data = response.json()

        return jsonify(weather_data)

    except requests.RequestException as error:
        return jsonify({
            "error": "Weather service unavailable",
            "details": str(error)
        }), 503

if __name__ == "__main__":
    app.run(debug=True)
