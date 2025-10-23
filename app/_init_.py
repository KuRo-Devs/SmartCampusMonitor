from ultralytics import YOLO
from sort import Sort

class PersonDetector:
    def __init__(self, model_path="models/yolov8n.pt", conf_threshold=0.5):
        # Load YOLOv8 model
        self.model = YOLO(model_path)
        self.conf_threshold = conf_threshold

        # Object tracker
        self.tracker = Sort(max_age=30, min_hits=3, iou_threshold=0.3)
        print(f"[INFO] YOLOv8 model loaded from {model_path}")

        # Virtual line for entry/exit detection
        self.line_y = 300  # adjust this depending on your camera view

        # Counters
        self.count_in = 0
        self.count_out = 0

        # Track memory
        self.track_memory = {}        # track ID → last y position
        self.track_label_timer = {}   # track ID → frames remaining to show label
        self.label_display_frames = 15  # number of frames to keep label after crossing

        self.crossed_line = set()

