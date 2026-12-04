from flask import Flask, request, jsonify, render_template 
import sqlite3
from datetime import datetime, timezone

app = Flask(__name__)

DATABASE = "gps_history.db"


# Create database
def init_db():
    conn = sqlite3.connect(DATABASE)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            latitude REAL,
            longitude REAL,
            accuracy REAL,
            speed REAL,
            timestamp TEXT
        )
    """)

    conn.commit()
    conn.close()


# Save GPS location
def save_location(lat, lon, accuracy, speed, timestamp):
    conn = sqlite3.connect(DATABASE)

    conn.execute("""
        INSERT INTO locations
        (latitude, longitude, accuracy, speed, timestamp)
        VALUES (?, ?, ?, ?, ?)
    """, (lat, lon, accuracy, speed, timestamp))

    conn.commit()
    conn.close()


# Phone tracking page
@app.route("/tracker")
def tracker():
    return render_template("tracker.html")


# Computer dashboard
@app.route("/")
def dashboard():
    return render_template("dashboard.html")


# Receive GPS data
@app.route("/api/location", methods=["POST"])
def receive_location():

    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "Invalid data"}), 400

    try:
        lat = float(data["latitude"])
        lon = float(data["longitude"])
        accuracy = float(data.get("accuracy", 0))
        speed = data.get("speed")
        speed = float(speed) if speed is not None else None

        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Invalid coordinates")

        if accuracy < 0 or (speed is not None and speed < 0):
            raise ValueError("Invalid GPS measurements")

        timestamp = datetime.now(timezone.utc).isoformat()

        save_location(
            lat, lon, accuracy, speed, timestamp
        )

        return jsonify({
            "status": "success",
            "message": "GPS location saved"
        })

    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Invalid GPS values"}), 400


# Get latest GPS location
@app.route("/api/latest")
def latest_location():

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    row = conn.execute("""
        SELECT * FROM locations
        ORDER BY id DESC LIMIT 1
    """).fetchone()

    conn.close()

    if row is None:
        return jsonify({"status": "waiting"})

    return jsonify(dict(row))


# Get location history
@app.route("/api/history")
def location_history():

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    rows = conn.execute("""
        SELECT latitude, longitude, timestamp
        FROM locations
        ORDER BY id DESC
        LIMIT 500
    """).fetchall()

    conn.close()

    return jsonify([dict(row) for row in reversed(rows)])


if __name__ == "__main__":
    init_db()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
