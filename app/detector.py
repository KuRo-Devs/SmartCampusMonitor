# ======================================================
# app/detector.py
# Smart Campus Monitor — YOLOv8 + Tracking + Alerts + Auto Scene Recognition + Reports
# ======================================================

import cv2
import numpy as np
from ultralytics import YOLO
from sort import Sort
from datetime import datetime, date
from app.logger import log_detection, log_alert
from app.report_generator import ReportGenerator, trigger_alert


# ======================================================
# Scene Recognition (自动场景识别)
# ======================================================
class SceneRecognizer:
    def __init__(self, model_path="models/scene_classifier.pt"):
        """
        一个轻量级YOLO分类模型，用于区分当前摄像头画面属于 Lab 还是 Corridor。
        注意：该模型与人物检测模型分开。
        """
        try:
            self.model = YOLO(model_path)
            print(f"[INFO] Scene recognizer loaded: {model_path}")
        except Exception as e:
            print(f"[WARN] Scene recognizer not loaded: {e}")
            self.model = None

    def classify_scene(self, frame):
        """返回场景标签 (Lab / Corridor)，如果模型未加载则返回 Unknown"""
        if self.model is None:
            return "Unknown"

        try:
            results = self.model.predict(frame, verbose=False)
            if hasattr(results[0], "probs") and results[0].probs is not None:
                label_id = int(results[0].probs.top1)
                label_name = self.model.names[label_id]
                return label_name
            else:
                return "Unknown"
        except Exception as e:
            print(f"[ERROR] Scene recognition failed: {e}")
            return "Unknown"


# ======================================================
# Person Detection + Tracking
# ======================================================
class PersonDetector:
    def __init__(self, model_path="models/yolov8n.pt", conf_threshold=0.5):
        self.model = YOLO(model_path)
        self.conf_threshold = conf_threshold
        # --- MODIFICATION: Updated SORT parameters for better stability ---
        self.tracker = Sort(max_age=50, min_hits=5, iou_threshold=0.2)
        print(f"[INFO] YOLOv8 model loaded from {model_path}")

        # Virtual line for entry/exit detection
        self.line_y = 300  # adjust for your camera
        self.line_proximity = 50  # pixels near line to show "walking" label

        # Counts
        self.count_in = 0
        self.count_out = 0

        # Tracking memory
        self.track_memory = {}  # track ID → last y position
        self.track_direction = {}  # track ID → current walking label
        self.track_label_timer = {}  # track ID → frames remaining to show label
        self.label_display_frames = 15  # how long to show "Walking IN/OUT"

        # Define a safe zone in the top-left corner for the scene label
        self.ui_safe_zone = {'x': 20, 'y': 10, 'w': 250, 'h': 60}

    def detect(self, frame):
        """Detect people in the frame."""
        results = self.model(frame, verbose=False)[0]
        detections = []

        for box in results.boxes:
            cls = int(box.cls[0])
            conf = float(box.conf[0])
            if self.model.names[cls] == "person" and conf >= self.conf_threshold:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                detections.append([x1, y1, x2, y2, conf])

        return np.array(detections)

    def update_counts(self, tracked_objects, zone_label="Unknown"):
        """Update IN/OUT counts and walking labels using the simplified logic."""
        for obj in tracked_objects:
            x1, y1, x2, y2, obj_id = map(int, obj)
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

            prev_y = self.track_memory.get(obj_id)
            direction_label = ""

            if prev_y is not None:
                # Crossing line downward → IN
                if prev_y < self.line_y <= cy:
                    self.count_in += 1
                    log_detection("IN", zone=zone_label)
                    direction_label = f"{zone_label}: Walking IN"
                    self.track_label_timer[obj_id] = self.label_display_frames
                # Crossing line upward → OUT
                elif prev_y > self.line_y >= cy:
                    self.count_out += 1
                    log_detection("OUT", zone=zone_label)
                    direction_label = f"{zone_label}: Walking OUT"
                    self.track_label_timer[obj_id] = self.label_display_frames
                # Near line → show walking label based on DIRECTION of travel
                elif abs(cy - self.line_y) <= self.line_proximity:
                    dy = cy - prev_y
                    if abs(dy) > 2:  # Ensure there is actual movement
                        if dy > 0:  # Moving downwards
                            direction_label = f"{zone_label}: Walking IN"
                        else:  # Moving upwards
                            direction_label = f"{zone_label}: Walking OUT"
                        self.track_label_timer[obj_id] = self.label_display_frames
                # Maintain label if timer > 0
                elif obj_id in self.track_label_timer and self.track_label_timer[obj_id] > 0:
                    direction_label = self.track_direction.get(obj_id, "")
                    self.track_label_timer[obj_id] -= 1

            self.track_memory[obj_id] = cy
            self.track_direction[obj_id] = direction_label

    def _is_in_safe_zone(self, x1, y1, x2, y2):
        """检查边界框是否与UI安全区域重叠。"""
        safe = self.ui_safe_zone
        return not (x2 < safe['x'] or x1 > safe['x'] + safe['w'] or y2 < safe['y'] or y1 > safe['y'] + safe['h'])

    def draw_tracked_objects(self, frame, tracked_objects):
        """Draw boxes, IDs, centers, and walking labels."""
        for obj in tracked_objects:
            x1, y1, x2, y2, obj_id = map(int, obj)
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

            # Only draw the box and label if it's not in the UI safe zone
            if not self._is_in_safe_zone(x1, y1, x2, y2):
                # Box
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.circle(frame, (cx, cy), 4, (0, 0, 255), -1)  # Red center dot

                # ID label
                cv2.putText(frame, f"ID {obj_id}", (x1, y1 - 25),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

                # Walking label on top of box
                label = self.track_direction.get(obj_id, "")
                if label:
                    cv2.putText(frame, label, (x1, y1 - 5),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

    def draw_static_ui(self, frame):
        """Draw the virtual line and counts."""
        frame_height, frame_width = frame.shape[:2]
        # Draw virtual line
        cv2.line(frame, (0, self.line_y), (frame_width, self.line_y), (0, 255, 255), 2)
        # Draw counts at the bottom left
        cv2.putText(frame, f"IN: {self.count_in}  OUT: {self.count_out}",
                    (20, frame_height - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)

    def draw_scene_label(self, frame, zone_label):
        """在左上角绘制场景标签，确保它总是在最上层。"""
        label = f"Scene: {zone_label}"
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.9
        thickness = 2
        (text_width, text_height), baseline = cv2.getTextSize(label, font, font_scale, thickness)

        text_x, text_y = 20, 40
        rec_x1, rec_y1 = text_x - 5, text_y - text_height - 5
        rec_x2, rec_y2 = text_x + text_width + 5, text_y + baseline + 5

        cv2.rectangle(frame, (rec_x1, rec_y1), (rec_x2, rec_y2), (0, 0, 0), -1)
        cv2.putText(frame, label, (text_x, text_y), font, font_scale, (255, 255, 0), thickness)


# ======================================================
# STREAMING FUNCTION
# ======================================================
def generate_frames(source="static/test_video.mp4"):  # --- MODIFICATION: Default to a video file
    """实时视频流 + 自动场景识别 + 警报 + 每日报告"""
    detector = PersonDetector(model_path="models/yolov8n.pt")
    scene_recognizer = SceneRecognizer("models/scene_classifier.pt")
    reporter = ReportGenerator()

    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        print(f"[WARN] Video source {source} not available.")
        # Create a blank frame if the video fails to load
        blank_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(blank_frame, f"Video '{source}' not found.", (50, 250),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        while True:
            _, buffer = cv2.imencode(".jpg", blank_frame)
            yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" +
                   buffer.tobytes() + b"\r\n")
        return

    alert_limit = 2
    alert_active = False
    last_report_date = None

    # Optimization: Run scene recognition only every N frames
    SCENE_RECOGNITION_INTERVAL = 30
    frame_count = 0
    zone_label = "Unknown"

    while True:
        ret, frame = cap.read()

        # --- MODIFICATION START ---
        # If the video ends, reset it to the beginning to loop it
        if not ret:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            continue
        # --- MODIFICATION END ---

        frame_count += 1

        # ✅ 自动场景识别 (Optimized)
        if frame_count % SCENE_RECOGNITION_INTERVAL == 0:
            zone_label = scene_recognizer.classify_scene(frame)

        # ✅ 人物检测与追踪
        detections = detector.detect(frame)
        tracked_objects = detector.tracker.update(detections)
        detector.update_counts(tracked_objects, zone_label)

        # --- DRAWING ORDER ---
        # 1. Draw static UI elements (line, counts)
        detector.draw_static_ui(frame)

        # 2. Draw tracking boxes and labels (will skip if in safe zone)
        detector.draw_tracked_objects(frame, tracked_objects)

        # 3. Draw the scene label last, so it's always on top
        detector.draw_scene_label(frame, zone_label)
        # --- END DRAWING ORDER ---

        # 🚨 警报逻辑
        current_people = len(tracked_objects)
        if current_people > alert_limit:
            if not alert_active:
                trigger_alert(camera_name="Camera 0", reason=f"{current_people} people detected in {zone_label}")
                log_alert(reason=f"{current_people} people detected", camera="Camera 0", zone=zone_label)
                alert_active = True

            cv2.putText(frame, f"ALERT! {current_people} people in {zone_label}",
                        (40, 80), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)
        else:
            alert_active = False

        # ✅ 每日报告
        current_date = date.today()
        if last_report_date != current_date:
            reporter.generate_daily_report()
            last_report_date = current_date

        # 输出帧
        _, buffer = cv2.imencode(".jpg", frame)
        yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" +
               buffer.tobytes() + b"\r\n")

    cap.release()