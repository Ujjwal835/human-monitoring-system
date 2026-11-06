
import os

# Bypass corporate proxy for direct camera communication.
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
from camera_config import fetch_enabled_camera

# Application configuration
MODEL_PATH = "models/yolo11n.pt"

HOST = "0.0.0.0"
PORT = 8090

app = Flask(__name__)

# Shared state between inference and streaming threads
lock = threading.Lock()

latest_frame = None
camera_connected = False
inference_running = False
camera_id = None
camera_name = None
camera_config_loaded = False
camera_config_error = None

# Runtime settings loaded from the database
CONFIDENCE = 0.35
IMAGE_SIZE = 640
TRACKER = "bytetrack.yaml"
CAMERA_FPS = 15

latest_metrics = {
    "fps": 0,
    "inference_ms": 0,
    "detections": 0,
    "active_person_count": 0,
    "track_ids": []
}


def parse_resolution(resolution):
    """Convert a resolution string such as 640x480 into dimensions."""
    try:
        width, height = map(
            int,
            resolution.lower().split("x")
        )

        if width <= 0 or height <= 0:
            raise ValueError

        return width, height

    except (ValueError, AttributeError):
        raise ValueError(
            "Invalid camera resolution. Expected format: WIDTHxHEIGHT"
        )


def inference_worker():
    global latest_frame
    global camera_connected, inference_running
    global camera_id, camera_name
    global camera_config_loaded, camera_config_error
    global CONFIDENCE, IMAGE_SIZE, TRACKER, CAMERA_FPS

    # 1. Retrieve camera configuration from backend
    print("[INFO] Fetching camera configuration...")

    try:
        camera = fetch_enabled_camera()

        settings = camera.get("settings") or {}

        CONFIDENCE = float(settings.get("confidence", 0.35))
        TRACKER = settings.get("tracker", "bytetrack.yaml")
        CAMERA_FPS = int(settings.get("fps", 15))

        width, height = parse_resolution(
            settings.get("resolution", "640x480")
        )

        # YOLO inference size uses the larger image dimension.
        IMAGE_SIZE = max(width, height)

        CAMERA_SOURCE = camera["source_uri"]

        camera_id = camera["camera_id"]
        camera_name = camera["name"]

        with lock:
            camera_config_loaded = True
            camera_config_error = None

        print(f"[INFO] Camera ID: {camera_id}")
        print(f"[INFO] Camera Name: {camera_name}")
        print(f"[INFO] Source Type: {camera['source_type']}")
        print(f"[INFO] Resolution: {width}x{height}")
        print(f"[INFO] Confidence: {CONFIDENCE}")
        print(f"[INFO] Tracker: {TRACKER}")
        print(f"[INFO] Configured FPS: {CAMERA_FPS}")

    except Exception as exc:
        with lock:
            camera_config_loaded = False
            camera_config_error = str(exc)
            inference_running = False
            camera_connected = False

        print(f"[ERROR] Camera configuration failed: {exc}")
        return

    # 2. Load YOLO model
    print("[INFO] Loading YOLO model...")

    try:
        model = YOLO(MODEL_PATH)

        device = 0 if torch.cuda.is_available() else "cpu"

        print(f"[INFO] Inference device: {device}")

        if device == 0:
            print(f"[INFO] GPU: {torch.cuda.get_device_name(0)}")

    except Exception as exc:
        with lock:
            inference_running = False
            camera_connected = False

        print(f"[ERROR] Model initialization failed: {exc}")
        return

    # 3. Connect to configured camera
    cap = cv2.VideoCapture(CAMERA_SOURCE, cv2.CAP_FFMPEG)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not cap.isOpened():
        print("[ERROR] Unable to connect to configured camera stream.")
        with lock:
            camera_connected = False
            inference_running = False
        cap.release()
        return

    with lock:
        camera_connected = True
        inference_running = True

    print("[INFO] Camera connected. Starting ByteTrack...")

    previous_time = time.perf_counter()
    fps = 0

    try:
        while True:
            success, frame = cap.read()

            if not success:
                with lock:
                    camera_connected = False

                print("[WARNING] Camera frame unavailable. Retrying...")
                time.sleep(1)
                continue

            with lock:
                camera_connected = True

            start_time = time.perf_counter()

            # YOLO detection + persistent ByteTrack tracking
            results = model.track(
                source=frame,
                persist=True,
                tracker=TRACKER,
                classes=[0],
                device=device,
                imgsz=IMAGE_SIZE,
                conf=CONFIDENCE,
                verbose=False
            )

            inference_ms = (
                time.perf_counter() - start_time
            ) * 1000

            result = results[0]

            # Extract tracking IDs
            track_ids = []

            if result.boxes is not None and result.boxes.id is not None:
                track_ids = result.boxes.id.int().cpu().tolist()

            detection_count = (
                len(result.boxes)
                if result.boxes is not None else 0
            )

            active_person_count = len(track_ids)

            # Plot bounding boxes and tracking IDs
            annotated_frame = result.plot()

            # Calculate smoothed processing FPS
            current_time = time.perf_counter()
            elapsed = current_time - previous_time
            previous_time = current_time

            instant_fps = 1 / elapsed if elapsed > 0 else 0
            fps = (0.8 * fps) + (0.2 * instant_fps)

            # Display system metrics on video
            cv2.putText(
                annotated_frame,
                f"FPS: {fps:.1f} | Inference: {inference_ms:.1f} ms",
                (15, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

            cv2.putText(
                annotated_frame,
                f"Active Persons: {active_person_count}",
                (15, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

            # Encode annotated frame as JPEG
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
                        "detections": detection_count,
                        "active_person_count": active_person_count,
                        "track_ids": track_ids
                    })

    finally:
        cap.release()

        with lock:
            camera_connected = False
            inference_running = False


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
        connected = camera_connected
        running = inference_running

        current_camera_id = camera_id
        current_camera_name = camera_name
        config_loaded = camera_config_loaded
        config_error = camera_config_error

    return jsonify({
        "service": "human-monitoring-video-engine",
        "camera": {
            "id": current_camera_id,
            "name": current_camera_name,
            "connected": connected,
            "config_loaded": config_loaded,
            "config_error": config_error
        },
        "inference_running": running,
        "device": "cuda:0" if torch.cuda.is_available() else "cpu",
        "gpu": torch.cuda.get_device_name(0)
        if torch.cuda.is_available() else None,
        "tracking": {
            "enabled": True,
            "tracker": TRACKER,
            "classes": ["person"]
        },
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
