import os

# Bypass corporate proxy for local camera communication.
for key in [
    "http_proxy",
    "https_proxy",
    "HTTP_PROXY",
    "HTTPS_PROXY",
    "all_proxy",
    "ALL_PROXY",
    "ftp_proxy",
    "FTP_PROXY"
]:
    os.environ.pop(key, None)



import cv2
import time
import torch
import threading

from flask import Flask, Response, jsonify
from ultralytics import YOLO

# Configuration
CAMERA_URL = "http://10.31.0.141:8081/video"
MODEL_PATH = "models/yolo11n.pt"

HOST = "0.0.0.0"
PORT = 8090

CONFIDENCE = 0.35
IMAGE_SIZE = 640

app = Flask(__name__)

# Shared state between inference and streaming threads
lock = threading.Lock()

latest_frame = None
camera_connected = False
inference_running = False
latest_metrics = {
    "fps": 0,
    "inference_ms": 0,
    "detections": 0
}


def inference_worker():
    global latest_frame, camera_connected, inference_running

    print("[INFO] Loading YOLO model...")

    model = YOLO(MODEL_PATH)

    device = 0 if torch.cuda.is_available() else "cpu"

    print(f"[INFO] Inference device: {device}")

    if device == 0:
        print(f"[INFO] GPU: {torch.cuda.get_device_name(0)}")

    cap = cv2.VideoCapture(CAMERA_URL)

    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not cap.isOpened():
        print("[ERROR] Unable to connect to webcam stream.")
        return

    camera_connected = True
    inference_running = True

    print("[INFO] Webcam connected. Starting inference...")

    previous_time = time.perf_counter()
    fps = 0

    while True:
        success, frame = cap.read()

        if not success:
            camera_connected = False
            print("[WARNING] Camera frame unavailable. Retrying...")
            time.sleep(1)
            continue

        camera_connected = True

        start_time = time.perf_counter()

        results = model.predict(
            source=frame,
            device=device,
            imgsz=IMAGE_SIZE,
            conf=CONFIDENCE,
            verbose=False
        )

        inference_ms = (time.perf_counter() - start_time) * 1000

        annotated_frame = results[0].plot()

        current_time = time.perf_counter()
        elapsed = current_time - previous_time
        previous_time = current_time

        instant_fps = 1 / elapsed if elapsed > 0 else 0
        fps = (0.8 * fps) + (0.2 * instant_fps)

        detection_count = len(results[0].boxes)

        # Add system metrics to video
        cv2.putText(
            annotated_frame,
            f"FPS: {fps:.1f} | Inference: {inference_ms:.1f} ms",
            (15, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        # Encode frame as JPEG
        success, buffer = cv2.imencode(
            ".jpg",
            annotated_frame,
            [cv2.IMWRITE_JPEG_QUALITY, 80]
        )

        if success:
            with lock:
                latest_frame = buffer.tobytes()
                latest_metrics.update({
                    "fps": round(fps, 2),
                    "inference_ms": round(inference_ms, 2),
                    "detections": detection_count
                })


def generate_frames():
    while True:
        with lock:
            frame = latest_frame

        if frame is None:
            time.sleep(0.05)
            continue

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" +
            frame +
            b"\r\n"
        )

        time.sleep(0.01)


@app.route("/health")
def health():
    with lock:
        metrics = latest_metrics.copy()

    return jsonify({
        "service": "human-monitoring-video-engine",
        "camera_connected": camera_connected,
        "inference_running": inference_running,
        "device": "cuda:0" if torch.cuda.is_available() else "cpu",
        "gpu": torch.cuda.get_device_name(0)
        if torch.cuda.is_available() else None,
        "metrics": metrics
    })


@app.route("/video")
def video():
    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


if __name__ == "__main__":
    worker = threading.Thread(
        target=inference_worker,
        daemon=True
    )

    worker.start()

    app.run(
        host=HOST,
        port=PORT,
        debug=False,
        threaded=True
    )
