import random
import json
from flask import Flask, render_template, jsonify, redirect, request
from config import Config
from models import db, Plant, SensorReading, WateringLog
import requests
from ai import ask_gemini, ask_gemini_vision
from datetime import datetime, timedelta

app = Flask(__name__)

# Database configuration
app.config.from_object(Config)
db.init_app(app)

# Create database tables
with app.app_context():
    db.create_all()

# Species-specific care profiles used for health checks and watering suggestions
CARE_PROFILES = {
    "money": {"min_moisture": 30, "max_moisture": 75, "min_light": 150, "max_light": 1200,
              "min_temp": 15, "max_temp": 32, "min_humidity": 35, "max_humidity": 80,
              "watering_interval_days": 5, "label": "Money Plant"},
    "aloe": {"min_moisture": 20, "max_moisture": 60, "min_light": 300, "max_light": 1500,
             "min_temp": 15, "max_temp": 33, "min_humidity": 30, "max_humidity": 70,
             "watering_interval_days": 12, "label": "Aloe Vera"},
    "snake": {"min_moisture": 20, "max_moisture": 65, "min_light": 100, "max_light": 1200,
              "min_temp": 14, "max_temp": 32, "min_humidity": 30, "max_humidity": 75,
              "watering_interval_days": 14, "label": "Snake Plant"},
}
DEFAULT_PROFILE = {"min_moisture": 30, "max_moisture": 80, "min_light": 200, "max_light": 1000,
                   "min_temp": 15, "max_temp": 32, "min_humidity": 35, "max_humidity": 80,
                   "watering_interval_days": 7, "label": "General Plant"}


def get_care_profile(plant):
    text = f"{plant.name} {plant.species or ''}".lower()
    for key, profile in CARE_PROFILES.items():
        if key in text:
            return profile
    return DEFAULT_PROFILE


def compute_health(plant, profile, reading):
    """Return status, reasons and suggestions for a plant given current readings."""
    reasons, suggestions, criticals = [], [], []

    m = reading.soil_moisture
    if m is not None:
        if m < profile["min_moisture"] - 10:
            criticals.append(f"Soil moisture is very low ({m:.0f}%).")
            suggestions.append("Water the plant thoroughly right away.")
        elif m < profile["min_moisture"]:
            reasons.append(f"Soil moisture is slightly low ({m:.0f}%).")
            suggestions.append("Check the soil and water if the top layer feels dry.")
        elif m > profile["max_moisture"] + 10:
            criticals.append(f"Soil is waterlogged ({m:.0f}%).")
            suggestions.append("Stop watering and improve drainage to avoid root rot.")
        elif m > profile["max_moisture"]:
            reasons.append(f"Soil is wetter than {profile['label']} likes ({m:.0f}%).")
            suggestions.append("Hold off watering until the soil dries a little.")

    t = reading.temperature
    if t is not None:
        if t > profile["max_temp"] + 5 or t < profile["min_temp"] - 5:
            criticals.append(f"Temperature is far out of range ({t:.0f}°C).")
            suggestions.append("Move the plant to a spot with a more stable temperature.")
        elif t > profile["max_temp"]:
            reasons.append(f"Temperature is a bit high ({t:.0f}°C).")
            suggestions.append("Move the plant somewhere cooler or provide afternoon shade.")
        elif t < profile["min_temp"]:
            reasons.append(f"Temperature is a bit low ({t:.0f}°C).")
            suggestions.append("Protect the plant from cold drafts.")

    h = reading.humidity
    if h is not None:
        if h < profile["min_humidity"] - 10:
            reasons.append(f"Air humidity is low ({h:.0f}%).")
            suggestions.append("Mist the leaves or place a water tray nearby.")
        elif h > profile["max_humidity"] + 10:
            reasons.append(f"Air humidity is very high ({h:.0f}%).")
            suggestions.append("Improve air circulation around the plant.")

    l = reading.light_level
    if l is not None:
        if l < profile["min_light"]:
            reasons.append(f"Light is low ({l:.0f} lux).")
            suggestions.append("Move the plant closer to a window or add grow light.")
        elif l > profile["max_light"]:
            reasons.append(f"Light is very intense ({l:.0f} lux).")
            suggestions.append("Provide some shade during peak sun hours.")

    if criticals:
        status = "Critical"
    elif reasons:
        status = "Needs Attention"
    else:
        status = "Healthy"

    if status == "Healthy":
        reasons.append(f"All conditions look good for a {profile['label']}.")
        suggestions.append("Keep monitoring regularly.")

    return status, reasons, suggestions


@app.route("/")
def home():
    return redirect("/dashboard")


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


# Simulated sensor API - generates a realistic reading, stores it, returns it
@app.route("/api/readings")
def readings():
    soil = round(random.uniform(20, 85), 1)
    light = round(random.uniform(100, 1400), 0)
    temperature = round(random.uniform(16, 34), 1)
    humidity = round(random.uniform(30, 80), 1)

    sensor_data = {
        "soil_moisture": soil,
        "light": light,
        "temperature": temperature,
        "humidity": humidity,
        "timestamp": datetime.utcnow().isoformat()
    }

    # Store a reading for each plant so history/analytics have data
    try:
        for plant in Plant.query.all():
            reading = SensorReading(
                plant_id=plant.id,
                soil_moisture=soil,
                light_level=light,
                temperature=temperature,
                humidity=humidity
            )
            plant.soil_moisture = soil
            plant.light_level = light
            plant.temperature = temperature
            plant.humidity = humidity
            db.session.add(reading)
        db.session.commit()
    except Exception:
        db.session.rollback()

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
                "location": plant.location,
                "image_url": plant.image_url,
                "planting_date": plant.planting_date.strftime('%Y-%m-%d') if plant.planting_date else None,
                "care_instructions": plant.care_instructions,
                "last_watered": plant.last_watered.strftime('%Y-%m-%d %H:%M') if plant.last_watered else None,
                "next_watering_date": plant.next_watering_date.strftime('%Y-%m-%d') if plant.next_watering_date else None,
                "soil_moisture": plant.soil_moisture,
                "temperature": plant.temperature,
                "humidity": plant.humidity,
                "light_level": plant.light_level
            })
        return jsonify(plant_list)

    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()

    if not name:
        return jsonify({"error": "Plant name is required"}), 400
    if len(name) > 100:
        return jsonify({"error": "Plant name is too long"}), 400

    image_url = data.get("image_url")
    if image_url and not (image_url.startswith("data:image/") or image_url.startswith("https://") or image_url.startswith("/")):
        return jsonify({"error": "Invalid image URL"}), 400

    new_plant = Plant(
        name=name,
        species=(data.get("species") or None),
        location=(data.get("location") or None),
        image_url=image_url,
        care_instructions=(data.get("care_instructions") or None),
        planting_date=datetime.utcnow()
    )

    db.session.add(new_plant)
    db.session.commit()

    return jsonify({
        "message": "Plant added successfully!",
        "id": new_plant.id
    }), 201


# Get a single plant's full profile
@app.route("/api/plants/<int:plant_id>", methods=["GET"])
def get_plant(plant_id):
    plant = db.session.get(Plant, plant_id)
    if not plant:
        return jsonify({"error": "Plant not found"}), 404

    return jsonify({
        "id": plant.id,
        "name": plant.name,
        "species": plant.species,
        "location": plant.location,
        "image_url": plant.image_url,
        "planting_date": plant.planting_date.strftime('%Y-%m-%d') if plant.planting_date else None,
        "care_instructions": plant.care_instructions,
        "last_watered": plant.last_watered.strftime('%Y-%m-%d %H:%M') if plant.last_watered else None,
        "next_watering_date": plant.next_watering_date.strftime('%Y-%m-%d') if plant.next_watering_date else None,
        "soil_moisture": plant.soil_moisture,
        "temperature": plant.temperature,
        "humidity": plant.humidity,
        "light_level": plant.light_level
    })


# Edit plant
@app.route("/api/plants/<int:plant_id>", methods=["PUT"])
def edit_plant(plant_id):
    plant = db.session.get(Plant, plant_id)
    if not plant:
        return jsonify({"error": "Plant not found"}), 404

    data = request.get_json(silent=True) or {}

    if "name" in data:
        name = (data.get("name") or "").strip()
        if not name:
            return jsonify({"error": "Plant name cannot be empty"}), 400
        plant.name = name
    if "species" in data:
        plant.species = data["species"] or None
    if "location" in data:
        plant.location = data["location"] or None
    if "image_url" in data:
        plant.image_url = data["image_url"] or None
    if "care_instructions" in data:
        plant.care_instructions = data["care_instructions"] or None

    db.session.commit()
    return jsonify({"message": "Plant updated successfully!"})


# Delete plant (also removes its history)
@app.route("/api/plants/<int:plant_id>", methods=["DELETE"])
def delete_plant(plant_id):
    plant = db.session.get(Plant, plant_id)
    if not plant:
        return jsonify({"error": "Plant not found"}), 404

    SensorReading.query.filter_by(plant_id=plant_id).delete()
    WateringLog.query.filter_by(plant_id=plant_id).delete()
    db.session.delete(plant)
    db.session.commit()
    return jsonify({"message": "Plant deleted successfully!"})


# Plant health status for a specific plant
@app.route("/api/plants/<int:plant_id>/health", methods=["GET"])
def plant_health(plant_id):
    plant = db.session.get(Plant, plant_id)
    if not plant:
        return jsonify({"error": "Plant not found"}), 404

    profile = get_care_profile(plant)
    latest = SensorReading.query.filter_by(plant_id=plant_id).order_by(SensorReading.timestamp.desc()).first()

    if not latest:
        return jsonify({"status": "Unknown", "reasons": ["No sensor readings yet."],
                        "suggestions": ["Wait for the first sensor reading."], "plant_type": profile["label"]})

    status, reasons, suggestions = compute_health(plant, profile, latest)
    return jsonify({
        "status": status,
        "reasons": reasons,
        "suggestions": suggestions,
        "plant_type": profile["label"],
        "readings": {
            "soil_moisture": latest.soil_moisture,
            "temperature": latest.temperature,
            "humidity": latest.humidity,
            "light": latest.light_level
        }
    })


# Watering Management
@app.route("/api/plants/<int:plant_id>/water", methods=["POST"])
def water_plant(plant_id):
    plant = db.session.get(Plant, plant_id)
    if not plant:
        return jsonify({"error": "Plant not found"}), 404

    now = datetime.utcnow()
    plant.last_watered = now
    profile = get_care_profile(plant)
    plant.next_watering_date = now + timedelta(days=profile["watering_interval_days"])
    db.session.add(WateringLog(plant_id=plant_id, timestamp=now, method="Manual"))
    db.session.commit()

    return jsonify({
        "message": f"Plant marked as watered! Next watering suggested on {plant.next_watering_date.strftime('%Y-%m-%d')}.",
        "last_watered": plant.last_watered.strftime('%Y-%m-%d %H:%M'),
        "next_watering_date": plant.next_watering_date.strftime('%Y-%m-%d')
    })


# Watering history for a plant
@app.route("/api/plants/<int:plant_id>/watering-history", methods=["GET"])
def watering_history(plant_id):
    plant = db.session.get(Plant, plant_id)
    if not plant:
        return jsonify({"error": "Plant not found"}), 404

    logs = WateringLog.query.filter_by(plant_id=plant_id).order_by(WateringLog.timestamp.desc()).limit(30).all()
    return jsonify([{
        "timestamp": log.timestamp.strftime('%Y-%m-%d %H:%M'),
        "method": log.method
    } for log in logs])


# Sensor history for charts - supports ?days=1|7|30
@app.route("/api/plants/<int:plant_id>/sensor-history", methods=["GET"])
def sensor_history(plant_id):
    plant = db.session.get(Plant, plant_id)
    if not plant:
        return jsonify({"error": "Plant not found"}), 404

    try:
        days = int(request.args.get("days", 1))
    except ValueError:
        days = 1
    days = min(max(days, 1), 30)

    since = datetime.utcnow() - timedelta(days=days)
    rows = (SensorReading.query
            .filter_by(plant_id=plant_id)
            .filter(SensorReading.timestamp >= since)
            .order_by(SensorReading.timestamp.asc())
            .all())

    return jsonify([{
        "timestamp": r.timestamp.strftime('%Y-%m-%d %H:%M'),
        "soil_moisture": r.soil_moisture,
        "temperature": r.temperature,
        "humidity": r.humidity,
        "light": r.light_level
    } for r in rows])


# ===== RAG: simple knowledge-base retrieval =====
KNOWLEDGE_FILE = "plants_knowledge.json"


def load_knowledge():
    """Load the plant knowledge base from JSON."""
    try:
        with open(KNOWLEDGE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def retrieve_knowledge(question):
    """Retrieve the most relevant knowledge entries for the question."""
    import re
    kb = load_knowledge()
    query = question.lower()
    words = set(re.findall(r"[a-z]+", query))

    scored = []
    for key, info in kb.items():
        key_words = set(key.lower().replace("_", " ").split())
        # also match words in aliases/name
        text = (key + " " + info.get("aliases", "")).lower()
        score = sum(1 for w in words if w in text)
        if score > 0:
            scored.append((score, key, info))

    scored.sort(key=lambda x: -x[0])
    top = scored[:2]  # top 2 relevant entries

    if not top:
        return ""

    lines = ["\n\nRelevant information from the plant knowledge base:"]
    for _, key, info in top:
        lines.append(f"- {key.replace('_', ' ').title()}: "
                     f"{info.get('care_tips', '')} "
                     f"Fertilizer: {info.get('fertilizer', '')} "
                     f"Pests: {info.get('pests', '')}")
    return "".join(lines)


# AI Chatbot with RAG (knowledge retrieval) + plant context
@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Question is required"}), 400
    if len(question) > 1000:
        return jsonify({"error": "Question is too long"}), 400

    context = ""
    plant_id = data.get("plant_id")
    if plant_id:
        plant = db.session.get(Plant, plant_id)
        if plant:
            latest = SensorReading.query.filter_by(plant_id=plant.id).order_by(SensorReading.timestamp.desc()).first()
            context = (
                f"\n\nThe user is asking about their plant named '{plant.name}' "
                f"(species: {plant.species or 'unknown'}, location: {plant.location or 'unknown'})."
            )
            if latest:
                context += (f" Current sensor readings: soil moisture {latest.soil_moisture}%, "
                            f"temperature {latest.temperature}°C, humidity {latest.humidity}%, "
                            f"light {latest.light_level} lux.")
            if plant.last_watered:
                context += f" It was last watered on {plant.last_watered.strftime('%Y-%m-%d')}."

    # RAG step: retrieve relevant knowledge from the JSON knowledge base
    rag_context = retrieve_knowledge(question)
    if plant_id:
        plant = db.session.get(Plant, plant_id)
        if plant:
            rag_context += retrieve_knowledge(plant.name + " " + (plant.species or ""))

    prompt = (
        "You are PlantCare AI, a friendly expert houseplant care assistant. "
        "Answer helpfully and concisely about watering, sunlight, diseases, fertilizers and plant growth. "
        "Use simple language and short bullet points where useful. "
        "Use the retrieved knowledge below as your primary source when it is relevant.\n"
        f"User question: {question}{context}{rag_context}"
    )

    response = ask_gemini(prompt)
    return jsonify({"response": response})


# AI Disease Detection from a leaf image (base64 data URL)
@app.route("/api/disease-detection", methods=["POST"])
def detect_disease():
    data = request.get_json(silent=True) or {}
    image_base64 = data.get("image")

    if not image_base64:
        return jsonify({"error": "Image is required"}), 400

    # Strip the data URL prefix if present, extract mime type
    mime_type = "image/jpeg"
    if image_base64.startswith("data:"):
        header, _, payload = image_base64.partition(",")
        if "image/png" in header:
            mime_type = "image/png"
        elif "image/webp" in header:
            mime_type = "image/webp"
        image_base64 = payload

    if len(image_base64) > 7_000_000:  # ~5MB binary
        return jsonify({"error": "Image is too large. Please upload a smaller image."}), 400

    prompt = (
        "You are a plant pathologist. Examine this plant leaf image carefully. "
        "1) Identify the plant if possible. "
        "2) State whether the leaf looks healthy or shows signs of disease, pests or nutrient deficiency. "
        "3) If there is a problem, list the most likely causes, the symptoms you can see, and practical treatment suggestions. "
        "4) Always finish with a clear statement if the diagnosis is uncertain and recommend consulting a local expert for confirmation. "
        "Keep the answer well structured and easy to read."
    )

    response = ask_gemini_vision(prompt, image_base64, mime_type)
    return jsonify({"response": response})


# Notifications and reminders
@app.route("/api/notifications", methods=["GET"])
def notifications():
    alerts = []
    now = datetime.utcnow()

    for plant in Plant.query.all():
        profile = get_care_profile(plant)

        # Watering reminders
        if plant.next_watering_date and plant.next_watering_date <= now:
            alerts.append({
                "plant_id": plant.id,
                "plant_name": plant.name,
                "type": "watering",
                "message": f"💧 {plant.name} is due for watering (scheduled {plant.next_watering_date.strftime('%Y-%m-%d')})."
            })
        elif plant.last_watered is None:
            alerts.append({
                "plant_id": plant.id,
                "plant_name": plant.name,
                "type": "watering",
                "message": f"💧 {plant.name} has never been watered. Use 'Mark as Watered' after watering."
            })

        # Abnormal sensor readings
        latest = SensorReading.query.filter_by(plant_id=plant.id).order_by(SensorReading.timestamp.desc()).first()
        if latest:
            status, reasons, _ = compute_health(plant, profile, latest)
            if status == "Critical":
                alerts.append({
                    "plant_id": plant.id,
                    "plant_name": plant.name,
                    "type": "sensor",
                    "message": f"🚨 {plant.name}: " + " ".join(reasons[:2])
                })

    return jsonify(alerts)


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
        return jsonify(response.json())
    except requests.RequestException as error:
        return jsonify({"error": "Weather service unavailable", "details": str(error)}), 503


if __name__ == "__main__":
    app.run(debug=True)
