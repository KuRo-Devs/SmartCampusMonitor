# ======================================================
# main.py — Smart Campus Monitor Main Entry
# ======================================================
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from app.routes import router
from app.report_generator import ReportGenerator
from app.config import CONFIG
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
import pytz
import os

app = FastAPI(title="Smart Campus Monitor")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPORTS_DIR = os.path.join(BASE_DIR, "data", )

# Static folders
app.mount("/static", StaticFiles(directory="static"), name="static")
# Serve HTML templates
templates = Jinja2Templates(directory="templates")
# --- FIX ---
app.mount("/data", StaticFiles(directory=os.path.join(BASE_DIR, "app", "data")), name="data")

# Include API routes
app.include_router(router)

# ============================================================
# ✅ New Route to View Alert Log
# ============================================================
@app.get("/view/alerts_log", response_class=HTMLResponse)
async def view_alerts_log():
    """
    Displays the contents of the alerts.log file in the browser.
    """
    alerts_log_path = CONFIG["alerts_log"]
    try:
        with open(alerts_log_path, "r", encoding="utf-8") as f:
            log_content = f.read()
    except FileNotFoundError:
        log_content = "Alert log file not found."
    except Exception as e:
        log_content = f"Error reading log file: {e}"

    # Simple HTML to display the log content with basic styling
    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Alert Log</title>
        <style>
            body {{ font-family: monospace; background-color: #f4f4f9; color: #333; padding: 20px; }}
            pre {{ background-color: #fff; border: 1px solid #ddd; padding: 15px; border-radius: 5px; white-space: pre-wrap; word-wrap: break-word; }}
            h1 {{ color: #333; }}
        </style>
    </head>
    <body>
        <h1>Full Alert Log</h1>
        <pre>{log_content}</pre>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

# ============================================================
# ✅ New Route to View Detection Log
# ============================================================
@app.get("/view/detections_log", response_class=HTMLResponse)
async def view_detections_log():
    """
    Displays the contents of the detections.log file in the browser.
    """
    detections_log_path = CONFIG["detections_log"]
    try:
        with open(detections_log_path, "r", encoding="utf-8") as f:
            log_content = f.read()
    except FileNotFoundError:
        log_content = "Detection log file not found."
    except Exception as e:
        log_content = f"Error reading log file: {e}"

    # Simple HTML to display the log content with basic styling
    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Detection Log</title>
        <style>
            body {{ font-family: monospace; background-color: #f4f4f9; color: #333; padding: 20px; }}
            pre {{ background-color: #fff; border: 1px solid #ddd; padding: 15px; border-radius: 5px; white-space: pre-wrap; word-wrap: break-word; }}
            h1 {{ color: #333; }}
        </style>
    </head>
    <body>
        <h1>Full Detection Log</h1>
        <pre>{log_content}</pre>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


# ------------------------------------------------------
# Daily Report Scheduler (11:59 PM)
# ------------------------------------------------------
def generate_daily_report_job():
    """Generate daily report at 11:59 PM local time."""
    tz = pytz.timezone("Asia/Kuala_Lumpur")  # Your local timezone
    today = datetime.now(tz).strftime("%Y-%m-%d")
    print(f"[SCHEDULER] Running daily report for {today}...")

    reporter = ReportGenerator()
    reporter.generate_daily_report()
    print("[SCHEDULER] Daily report generation complete ✅")

# Initialize scheduler
scheduler = BackgroundScheduler(timezone=pytz.timezone("Asia/Kuala_Lumpur"))
scheduler.add_job(generate_daily_report_job, "cron", hour=23, minute=59)  # 11:59 PM daily
scheduler.start()

# ------------------------------------------------------
# Run App
# ------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000)