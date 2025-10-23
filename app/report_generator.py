# ======================================================
# app/report_generator.py
# 生成日报 + 存储警报信息供 dashboard 使用
# ======================================================

import os
import csv
from datetime import datetime, date
from collections import defaultdict

# ------------------------------------------------------
# 📁 Base paths
# ------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
REPORT_DIR = os.path.join(DATA_DIR, "reports")
LOG_FILE = os.path.join(REPORT_DIR, "detections.log")

# ------------------------------------------------------
# 🚨 全局警报信息存储
# ------------------------------------------------------
active_alerts = []
alert_data = {"count": 0, "date": date.today()}


def trigger_alert(camera_name="Unknown", reason="Overcrowded"):
    """
    🚨 当检测逻辑触发警报时调用此函数
    - 自动记录时间戳
    - 保存至 active_alerts 列表
    - 每天自动清空旧的警报
    """
    today = date.today()
    if alert_data["date"] != today:
        alert_data["count"] = 0
        alert_data["date"] = today
        active_alerts.clear()

    alert_data["count"] += 1
    timestamp = datetime.now().strftime("%H:%M:%S")
    alert_msg = f"[{timestamp}] {camera_name} - {reason}"
    active_alerts.append(alert_msg)
    print(f"[ALERT] Triggered! {alert_msg}")


def get_active_alerts():
    """
    📤 返回当天所有触发的警报（供 dashboard 或 live feed 调用）
    """
    today = date.today()
    if alert_data["date"] != today:
        alert_data["count"] = 0
        alert_data["date"] = today
        active_alerts.clear()

    return {"alerts": active_alerts}


# ------------------------------------------------------
# 📊 日报生成器
# ------------------------------------------------------
class ReportGenerator:
    def __init__(self):
        os.makedirs(REPORT_DIR, exist_ok=True)

    def generate_daily_report(self, date_str=None):
        """
        📅 根据日志文件生成当天的进出统计报表
        每条日志格式示例：
        2025-10-21 21:41:12, Main Entrance, IN
        """
        if date_str is None:
            date_str = datetime.now().strftime("%Y-%m-%d")

        if not os.path.exists(LOG_FILE):
            print(f"[WARNING] No log file found at {LOG_FILE}")
            return None

        hourly_counts = defaultdict(lambda: {"IN": 0, "OUT": 0})

        with open(LOG_FILE, "r") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue

                parts = line.split(",")
                if len(parts) < 3:
                    continue

                timestamp_str = parts[0].strip()
                direction = parts[2].strip().upper()

                try:
                    timestamp = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    continue

                if timestamp.strftime("%Y-%m-%d") != date_str:
                    continue

                hour = timestamp.strftime("%H:00")
                if direction in ["IN", "OUT"]:
                    hourly_counts[hour][direction] += 1

        # ✅ 写入 CSV 报表
        report_filename = f"daily_report_{date_str.replace('-', '')}.csv"
        report_path = os.path.join(REPORT_DIR, report_filename)

        with open(report_path, "w", newline="") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(["Hour", "Entries (IN)", "Exits (OUT)"])
            for hour in sorted(hourly_counts.keys()):
                writer.writerow([
                    hour,
                    hourly_counts[hour]["IN"],
                    hourly_counts[hour]["OUT"]
                ])

        print(f"[INFO] Daily report saved → {report_path}")
        return report_path


# ------------------------------------------------------
# 🧪 调试运行
# ------------------------------------------------------
if __name__ == "__main__":
    gen = ReportGenerator()
    gen.generate_daily_report()
