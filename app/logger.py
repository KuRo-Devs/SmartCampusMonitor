# app/logger.py
from datetime import datetime
from app.config import CONFIG
import os

LOG_FILE = CONFIG["detections_log"]
# --- ADD THIS LINE ---
ALERT_LOG_FILE = CONFIG["alerts_log"]
CSV_FILE = os.path.join(os.path.dirname(LOG_FILE), "detections.csv")

# Ensure directories exist
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)


def log_detection(direction: str, camera: str = None, zone: str = None):
    """Log IN/OUT detection with timestamp and camera only."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if camera is None:
        camera = CONFIG.get("location_name", "Unknown")

    # --- Text log (timestamp, camera, direction only) ---
    log_line = f"{timestamp}, {camera}, {direction}\n"

    with open(LOG_FILE, "a") as f:
        f.write(log_line)

    # --- CSV log ---
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w") as f:
            f.write("timestamp,camera,direction\n")

    with open(CSV_FILE, "a") as f:
        f.write(log_line)

# --- ADD THIS NEW FUNCTION ---
def log_alert(reason: str, camera: str = None, zone: str = None):
    """Log a security alert with timestamp and reason."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if camera is None:
        camera = CONFIG.get("location_name", "Unknown")

    # --- Text log for alerts ---
    log_line = f"[ALERT] {timestamp} - Camera: {camera} - Reason: {reason} - Zone: {zone}\n"

    with open(ALERT_LOG_FILE, "a") as f:
        f.write(log_line)
