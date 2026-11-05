
import os
import time

# Prevent OpenCV/FFmpeg from using the corporate HTTP proxy
for key in [
    "http_proxy", "https_proxy",
    "HTTP_PROXY", "HTTPS_PROXY",
    "all_proxy", "ALL_PROXY"
]:
    os.environ.pop(key, None)

import cv2
import torch
from ultralytics import YOLO

CAMERA_URL = "http://10.31.0.141:8081/video"
MODEL_PATH = "models/yolo11n.pt"

print("[INFO] Loading YOLO model...")
model = YOLO(MODEL_PATH)

device = 0 if torch.cuda.is_available() else "cpu"
print(f"[INFO] Device: {device}")

if device == 0:
    print(f"[INFO] GPU: {torch.cuda.get_device_name(0)}")

print("[INFO] Connecting to webcam...")
cap = cv2.VideoCapture(CAMERA_URL, cv2.CAP_FFMPEG)

if not cap.isOpened():
    raise RuntimeError("Unable to open webcam stream")

print("[SUCCESS] Webcam connected")

try:
    for i in range(10):
        success, frame = cap.read()

        if not success:
            print(f"[WARNING] Could not read frame {i + 1}")
            continue

        start = time.perf_counter()

        results = model.predict(
            source=frame,
            device=device,
            imgsz=640,
            conf=0.35,
            verbose=False
        )

        inference_ms = (time.perf_counter() - start) * 1000

        detections = results[0].boxes

        print(
            f"[FRAME {i + 1}] "
            f"Detections: {len(detections)} | "
            f"Inference: {inference_ms:.2f} ms"
        )

        for box in detections:
            class_id = int(box.cls[0])
            confidence = float(box.conf[0])
            label = model.names[class_id]

            print(f"    {label}: {confidence:.2f}")

finally:
    cap.release()
    print("[INFO] Camera released")
