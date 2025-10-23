# app/routes.py
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from app.detector import generate_frames
from app.logger import LOG_FILE
# We no longer need get_active_alerts from report_generator for this
# from app.report_generator import get_active_alerts
from app.config import CONFIG
from app.detector import predict_scene
from datetime import datetime, timedelta, date
from apscheduler.schedulers.background import BackgroundScheduler
import os

router = APIRouter()
templates = Jinja2Templates(directory="templates")

# ----------------------------
# Weekly totals cache
# ----------------------------
weekly_totals_cache = {"labels": [], "in": [], "out": []}


def calculate_weekly_totals():
    global weekly_totals_cache
    weekly_totals_cache = {"labels": [], "in": [], "out": []}
    today = datetime.now().date()
    for i in range(6, -1, -1):  # last 7 days
        day = today - timedelta(days=i)
        day_str = day.strftime("%Y-%m-%d")
        total_in = total_out = 0

        if os.path.exists(LOG_FILE):
            with open(LOG_FILE, "r") as f:
                for line in f:
                    parts = line.strip().split(", ")
                    if len(parts) == 3:
                        timestamp, camera, direction = parts
                        if timestamp.startswith(day_str):
                            if direction == "IN":
                                total_in += 1
                            elif direction == "OUT":
                                total_out += 1

        weekly_totals_cache["labels"].append(day.strftime("%a"))  # Mon, Tue, etc.
        weekly_totals_cache["in"].append(total_in)
        weekly_totals_cache["out"].append(total_out)

    print("[INFO] Weekly totals updated:", weekly_totals_cache)


# Scheduler: run daily at midnight
scheduler = BackgroundScheduler()
scheduler.add_job(calculate_weekly_totals, "cron", hour=0, minute=0)
scheduler.start()

# Populate once at startup
calculate_weekly_totals()


# ----------------------------
# HTML pages
# ----------------------------
@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@router.get("/reports", response_class=HTMLResponse)
async def reports(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})


# ----------------------------
# Video streaming
# ----------------------------
@router.get("/video_feed/{cam_id}")
def video_feed(cam_id: int):
    return StreamingResponse(
        generate_frames(source=cam_id),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


# ----------------------------
# API: recent logs + today counts
# ----------------------------
@router.get("/api/logs")
async def get_logs():
    logs = []
    counts_today = {"IN": 0, "OUT": 0}
    today_date = datetime.now().strftime("%Y-%m-%d")

    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, "r") as f:
            for line in f:
                parts = line.strip().split(", ")
                if len(parts) == 3:
                    timestamp, camera, direction = parts
                    logs.append({"time": timestamp, "camera": camera, "direction": direction})
                    if timestamp.startswith(today_date):
                        if direction == "IN":
                            counts_today["IN"] += 1
                        elif direction == "OUT":
                            counts_today["OUT"] += 1

    return JSONResponse({"logs": logs, "today_counts": counts_today})


# ----------------------------
# API: today's totals (for top KPI cards)
# ----------------------------
@router.get("/api/daily_totals")
async def daily_totals():
    totals = {"IN": 0, "OUT": 0}
    today_date = datetime.now().strftime("%Y-%m-%d")

    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, "r") as f:
            for line in f:
                parts = line.strip().split(", ")
                if len(parts) == 3:
                    timestamp, camera, direction = parts
                    if timestamp.startswith(today_date):
                        if direction == "IN":
                            totals["IN"] += 1
                        elif direction == "OUT":
                            totals["OUT"] += 1

    return JSONResponse(totals)


# ----------------------------
# API: weekly totals (for charts)
# ----------------------------
@router.get("/api/weekly_totals")
async def weekly_totals():
    return JSONResponse(weekly_totals_cache)


# ============================================================
# ✅ Active Alerts API (Updated for 10 Latest)
# ============================================================
@router.get("/api/active_alerts")
async def active_alerts_api():
    """
    Reads the alerts log and returns the 10 most recent alerts for today.
    """
    alerts_log_path = CONFIG["alerts_log"]
    today_str = datetime.now().strftime("%Y-%m-%d")
    latest_alerts = []

    try:
        with open(alerts_log_path, "r", encoding="utf-8") as f:
            # Read all lines, filter for today, and strip whitespace
            todays_alerts_lines = [line.strip() for line in f if today_str in line]

            # Reverse the list to get the newest first
            todays_alerts_lines.reverse()

            # Take the top 10
            latest_alerts = todays_alerts_lines[:10]

    except FileNotFoundError:
        # If the log file doesn't exist, return an empty list
        pass
    except Exception as e:
        # Log the error for debugging but return empty to not break the frontend
        print(f"[ERROR] Could not read alerts log: {e}")
        pass

    return JSONResponse(latest_alerts)


# ============================================================
# ✅ Traffic Sources API (Updated)
# ============================================================
@router.get("/api/alerts_summary")
async def get_alerts_summary():
    """
    Calculates the percentage of alerts from each camera for the current day.
    """
    alerts_log_path = CONFIG["alerts_log"]
    camera_mapping = CONFIG.get("camera_mapping", {})
    today_str = datetime.now().strftime("%Y-%m-%d")
    alert_counts = {}

    try:
        with open(alerts_log_path, "r") as f:
            for line in f:
                # Only process alerts from today
                if line.startswith("[ALERT]") and today_str in line:
                    try:
                        # Example line: [ALERT] 2023-10-27 10:30:00 - Camera: Camera 0 - Reason: ...
                        camera_part = line.split("Camera: ")[1].split(" -")[0]
                        camera_name = camera_part.strip()

                        # Use the friendly name from the config if available
                        friendly_name = camera_mapping.get(camera_name, camera_name)

                        alert_counts[friendly_name] = alert_counts.get(friendly_name, 0) + 1
                    except IndexError:
                        # If the line is malformed, just skip it
                        continue

    except FileNotFoundError:
        # If no log file exists for today, return empty data
        return {"labels": ["No Alerts"], "data": [100]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not read log file: {e}")

    if not alert_counts:
        return {"labels": ["No Alerts"], "data": [100]}

    total_alerts = sum(alert_counts.values())
    if total_alerts == 0:
        return {"labels": list(alert_counts.keys()), "data": [0] * len(alert_counts)}

    # Calculate percentages and round them
    percentages = [round((count / total_alerts) * 100) for count in alert_counts.values()]

    return {
        "labels": list(alert_counts.keys()),
        "data": percentages
    }


# ============================================================
# ✅ NEW: Daily Alerts Total
# ============================================================
@router.get("/api/daily_alerts")
async def get_daily_alerts():
    """
    Reads the alerts log and returns the total number of alerts for the current day.
    """
    alerts_log_path = CONFIG["alerts_log"]
    today_str = datetime.now().strftime("%Y-%m-%d")
    daily_alert_count = 0

    try:
        with open(alerts_log_path, "r") as f:
            for line in f:
                # Log format: [ALERT] 2023-10-27 10:30:00 - Camera: ...
                if line.startswith("[ALERT]") and today_str in line:
                    daily_alert_count += 1
    except FileNotFoundError:
        # If the log file doesn't exist yet, the count is 0.
        return {"alerts": 0}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not read log file: {e}")

    return {"alerts": daily_alert_count}

