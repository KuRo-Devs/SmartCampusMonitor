# app/config.py
import os

APP_DIR = os.path.dirname(os.path.abspath(__file__))

# Directories
STATIC_DIR = os.path.join(APP_DIR, "static")
DATA_DIR = os.path.join(APP_DIR, "data")
LOG_DIR = os.path.join(DATA_DIR, "reports")  # for logs

# Files
DETECTIONS_LOG = os.path.join(LOG_DIR, "detections.log")
ALERTS_LOG = os.path.join(LOG_DIR, "alerts.log")

# Model path
MODEL_PATH = os.path.join(APP_DIR, "models", "yolov8n.pt")

# --- ADD THIS SECTION ---
# Define friendly names for your cameras
CAMERA_MAPPING = {
    "Camera 0": "Main Entrance",
    "Camera 1": "Back Entrance",
    # Add more cameras here as you expand
}
# --- END ADDITION ---

# Ensure directories exist
os.makedirs(LOG_DIR, exist_ok=True)

# Other config
CONFIG = {
    "model_path": MODEL_PATH,
    "report_dir": LOG_DIR,
    "detections_log": DETECTIONS_LOG,
    "alerts_log": ALERTS_LOG,
    "location_name": "Main Gate",
    "confidence_threshold": 0.5,
    "camera_source": 0,
    # --- ADD THIS LINE ---
    "camera_mapping": CAMERA_MAPPING,
}