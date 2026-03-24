from flask import Flask, request, jsonify, render_template
import sqlite3

app = Flask(__name__)

# -------------------------------
# Database
# -------------------------------
def get_db_connection():
    conn = sqlite3.connect("tracking.db")
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS gps_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id TEXT,
            latitude REAL,
            longitude REAL,
            timestamp TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id TEXT,
            trip_count INTEGER,
            recorded_time TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS violations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id TEXT,
            violation_type TEXT,
            recorded_time TEXT
        )
    """)

    conn.commit()
    conn.close()

# -------------------------------
# Static Data
# -------------------------------
registered_vehicles = {
    "TN09AB1234": {
        "permit_id": "PERMIT001",
        "max_trips": 5,
        "active": True
    }
}

EXCAVATION_ZONE = {
    "lat_min": 13.0800,
    "lat_max": 13.0850,
    "lon_min": 80.2650,
    "lon_max": 80.2700
}

DUMP_ZONE = {
    "lat_min": 13.0900,
    "lat_max": 13.0950,
    "lon_min": 80.2750,
    "lon_max": 80.2800
}

ROUTE_CORRIDOR = {
    "lat_min": 13.0800,
    "lat_max": 13.0950,
    "lon_min": 80.2650,
    "lon_max": 80.2800
}

vehicle_state = {
    "TN09AB1234": {
        "in_excavation": True,
        "trip_active": False,
        "trip_count": 0
    }
}

vehicle_violation = {"TN09AB1234": False}
route_violation = {"TN09AB1234": False}

def is_inside_zone(lat, lon, zone):
    return (
        zone["lat_min"] <= lat <= zone["lat_max"] and
        zone["lon_min"] <= lon <= zone["lon_max"]
    )

# -------------------------------
# Routes
# -------------------------------
@app.route("/")
def home():
    return "Backend Server Running"

# ✅ STEP-8.6: DASHBOARD ROUTE (ADDED HERE)
@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

# Dashboard data API
@app.route("/dashboard_data", methods=["GET"])
def dashboard_data():
    vehicle_id = "TN09AB1234"
    state = vehicle_state[vehicle_id]

    return jsonify({
        "vehicle_id": vehicle_id,
        "trip_count": state["trip_count"],
        "trip_limit": registered_vehicles[vehicle_id]["max_trips"],
        "trip_violation": vehicle_violation[vehicle_id],
        "route_violation": route_violation[vehicle_id]
    })

# GPS receive API
@app.route("/send_gps", methods=["POST"])
def receive_gps():
    if not request.is_json:
        return jsonify({"error": "Request must be JSON"}), 415

    data = request.get_json()

    required_fields = ["vehicle_id", "latitude", "longitude", "timestamp"]
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing field: {field}"}), 400

    vehicle_id = data["vehicle_id"]
    latitude = data["latitude"]
    longitude = data["longitude"]

    state = vehicle_state[vehicle_id]

    inside_excavation = is_inside_zone(latitude, longitude, EXCAVATION_ZONE)
    inside_dump = is_inside_zone(latitude, longitude, DUMP_ZONE)
    inside_route = is_inside_zone(latitude, longitude, ROUTE_CORRIDOR)

    if state["in_excavation"] and not inside_excavation:
        state["trip_active"] = True
        state["in_excavation"] = False

    if state["trip_active"] and inside_dump:
        state["trip_active"] = False
        state["trip_count"] += 1
        state["in_excavation"] = True

    if state["trip_count"] > registered_vehicles[vehicle_id]["max_trips"]:
        vehicle_violation[vehicle_id] = True

    if not inside_route:
        route_violation[vehicle_id] = True
        vehicle_violation[vehicle_id] = True

    return jsonify({
        "status": "VIOLATION DETECTED" if vehicle_violation[vehicle_id] else "GPS processed",
        "vehicle_id": vehicle_id,
        "trip_count": state["trip_count"]
    })

# -------------------------------
# Start Server
# -------------------------------
if __name__ == "__main__":
    create_tables()
    app.run(debug=True)