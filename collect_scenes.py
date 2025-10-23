import cv2
import os
from datetime import datetime

# 输出资料夹
DATASET_DIR = "datasets/train"
os.makedirs(f"{DATASET_DIR}/Lab", exist_ok=True)
os.makedirs(f"{DATASET_DIR}/Corridor", exist_ok=True)

# 摄像头
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("[ERROR] 无法打开摄像头")
    exit()

print("""
=====================================
 Smart Campus Scene Collector
=====================================
按以下按键采集图片：
[L]  保存为 Lab
[C]  保存为 Corridor
[Q]  退出程序
=====================================
""")

count_lab, count_corridor = 0, 0

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # 显示说明
    cv2.putText(frame, "Press [L] for Lab, [C] for Corridor, [Q] to Quit",
                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    cv2.imshow("Scene Collector", frame)

    key = cv2.waitKey(1) & 0xFF

    if key == ord('l'):
        filename = f"{DATASET_DIR}/Lab/{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        cv2.imwrite(filename, frame)
        count_lab += 1
        print(f"[✔] Saved {filename} (Lab Total: {count_lab})")

    elif key == ord('c'):
        filename = f"{DATASET_DIR}/Corridor/{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        cv2.imwrite(filename, frame)
        count_corridor += 1
        print(f"[✔] Saved {filename} (Corridor Total: {count_corridor})")

    elif key == ord('q'):
        print("[INFO] 采集结束")
        break

cap.release()
cv2.destroyAllWindows()
