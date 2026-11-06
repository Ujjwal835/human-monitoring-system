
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
import uuid
from flask import Flask, Response, jsonify
from ultralytics import YOLO
from camera_config import (
    fetch_enabled_camera,
    start_camera_session,
    close_camera_session,
)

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


# Camera session state
session_retry_at = 0
camera_db_id = None
active_session_id = None
session_status = "not_started"
session_api_error = None
disconnect_started_at = None

# Runtime settings loaded from the database
CONFIDENCE = 0.35
IMAGE_SIZE = 640
TRACKER = "bytetrack.yaml"
CAMERA_FPS = 15

# Camera reconnection configuration
RECONNECT_INITIAL_DELAY = 1
RECONNECT_MAX_DELAY = 30
MAX_CONSECUTIVE_READ_FAILURES = 5
SESSION_RETRY_INTERVAL = 5
STABLE_CONNECTION_SECONDS = 30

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

def reset_tracker(model):
    """Reset ByteTrack state after a camera session expires."""
    predictor = getattr(model, "predictor", None)

    if predictor is None:
        print("[WARNING] Predictor not initialized. Cannot reset tracker.")
        return

    trackers = getattr(predictor, "trackers", [])

    for tracker in trackers:
        reset = getattr(tracker, "reset", None)

        if callable(reset):
            reset()
            print("[INFO] ByteTrack state reset.")

def start_or_resume_camera_session():
    """Start a new session or reuse the existing session after a short outage."""
    global active_session_id, session_status
    global session_api_error, disconnect_started_at
    global session_retry_at

    if not camera_db_id:
        print("[ERROR] Database camera ID is unavailable.")
        return

    # Reuse an existing running session after a short interruption.
    if active_session_id and session_status == "running":
        disconnect_started_at = None
        print(f"[INFO] Resuming camera session: {active_session_id}")
        return

    # Avoid repeatedly calling the backend on every video frame.
    if time.monotonic() < session_retry_at:
        return

    # Generate an ID once and reuse it for API retries.
    if active_session_id is None:
        active_session_id = str(uuid.uuid4())

    current_session_id = active_session_id

    with lock:
        session_status = "starting"

    session_retry_at = (
        time.monotonic() + SESSION_RETRY_INTERVAL
    )

    try:
        response = start_camera_session(
            camera_db_id,
            current_session_id,
        )

        with lock:
            session_status = response.get("status", "running")
            session_api_error = None
            disconnect_started_at = None

        session_retry_at = 0

        print(
            f"[INFO] Camera session started: {current_session_id}"
        )

    except Exception as exc:
        with lock:
            session_status = "registration_failed"
            session_api_error = str(exc)

        print(f"[ERROR] Camera session registration failed: {exc}")

def mark_camera_disconnected():
    """Record when the current camera disconnection began."""
    global disconnect_started_at

    if disconnect_started_at is None:
        disconnect_started_at = time.monotonic()


def expire_camera_session(model):
    """Close the session and reset tracking after the grace period."""
    global active_session_id, session_status
    global session_api_error, disconnect_started_at
    global session_retry_at

    if active_session_id is None or disconnect_started_at is None:
        return

    disconnected_for = (
        time.monotonic() - disconnect_started_at
    )

    if disconnected_for < STABLE_CONNECTION_SECONDS:
        return

    expired_session_id = active_session_id

    try:
        close_camera_session(expired_session_id)

        print(
            f"[INFO] Camera session closed: {expired_session_id}"
        )

        with lock:
            session_status = "ended"
            session_api_error = None

    except Exception as exc:
        print(f"[ERROR] Camera session closure failed: {exc}")

        with lock:
            session_status = "close_failed"
            session_api_error = str(exc)

    # Expire the local session even if the backend is unavailable.
    # The next session creation will mark any orphaned running
    # session as interrupted through the backend API.
    with lock:
        active_session_id = None
        disconnect_started_at = None
        session_retry_at = 0

    reset_tracker(model)

def wait_before_reconnect(delay, model):
    """Wait before reconnecting while checking session expiration."""
    deadline = time.monotonic() + delay

    while True:
        expire_camera_session(model)

        remaining = deadline - time.monotonic()

        if remaining <= 0:
            break

        time.sleep(min(1, remaining))


def inference_worker():
    global latest_frame
    global camera_connected, inference_running
    global camera_id, camera_db_id, camera_name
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
        camera_db_id = camera["id"]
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

    
    # 3. Connect to configured camera with automatic recovery

    device = 0 if torch.cuda.is_available() else "cpu"

    reconnect_delay = RECONNECT_INITIAL_DELAY

    with lock:
        inference_running = True
        camera_connected = False

    previous_time = time.perf_counter()
    fps = 0

    while True:
        print("[INFO] Connecting to camera stream...")

        cap = cv2.VideoCapture(
            CAMERA_SOURCE,
            cv2.CAP_FFMPEG
        )

        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        if not cap.isOpened():
            print(
                f"[WARNING] Camera connection failed. "
                f"Retrying in {reconnect_delay}s..."
            )

            cap.release()

            with lock:
                camera_connected = False

            mark_camera_disconnected()

            wait_before_reconnect(reconnect_delay, model)

            reconnect_delay = min(
                reconnect_delay * 2,
                RECONNECT_MAX_DELAY
            )

            continue

        print("[INFO] Camera stream opened.")
        
        # Expire an old session if the outage exceeded the grace period.
        expire_camera_session(model)

        # Start a new session or resume the existing one.
        start_or_resume_camera_session()

        with lock:
            camera_connected = True

        connection_started_at = time.monotonic()
        consecutive_failures = 0

        try:
            while True:
                success, frame = cap.read()

                if not success:
                    consecutive_failures += 1

                    with lock:
                        camera_connected = False
                    mark_camera_disconnected()

                    print(
                        f"[WARNING] Frame read failed "
                        f"({consecutive_failures}/"
                        f"{MAX_CONSECUTIVE_READ_FAILURES})"
                    )

                    if consecutive_failures >= MAX_CONSECUTIVE_READ_FAILURES:
                        print(
                            "[WARNING] Too many read failures. "
                            "Reconnecting camera..."
                        )
                        break

                    time.sleep(0.1)
                    continue

                # Successful frame
                consecutive_failures = 0
                
                # Check whether the previous session exceeded its grace period.
                expire_camera_session(model)
                
                # Retry session registration if the backend was temporarily unavailable.
                # Also clear the disconnect timer after a short interruption.
                if session_status != "running" or disconnect_started_at is not None:
                    start_or_resume_camera_session()

                with lock:
                    camera_connected = True

                # Reset backoff only after a stable connection.
                if (
                    time.monotonic() - connection_started_at
                    >= STABLE_CONNECTION_SECONDS
                ):
                    reconnect_delay = RECONNECT_INITIAL_DELAY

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

                if (
                    result.boxes is not None
                    and result.boxes.id is not None
                ):
                    track_ids = (
                        result.boxes.id.int().cpu().tolist()
                    )

                detection_count = (
                    len(result.boxes)
                    if result.boxes is not None else 0
                )

                active_person_count = len(track_ids)

                annotated_frame = result.plot()

                # Calculate processing FPS
                current_time = time.perf_counter()
                elapsed = current_time - previous_time
                previous_time = current_time

                instant_fps = (
                    1 / elapsed if elapsed > 0 else 0
                )

                fps = (0.8 * fps) + (0.2 * instant_fps)

                # Display metrics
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

                # Encode frame
                encoded, buffer = cv2.imencode(
                    ".jpg",
                    annotated_frame,
                    [cv2.IMWRITE_JPEG_QUALITY, 80]
                )

                if encoded:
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
            mark_camera_disconnected()

            with lock:
                camera_connected = False

            print("[INFO] Camera connection released.")

        print(
            f"[INFO] Reconnecting in {reconnect_delay} seconds..."
        )

        wait_before_reconnect(reconnect_delay, model)


        reconnect_delay = min(
            reconnect_delay * 2,
            RECONNECT_MAX_DELAY
        )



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

        current_session_id = active_session_id
        current_session_status = session_status
        current_session_error = session_api_error

    return jsonify({
        "service": "human-monitoring-video-engine",

        "camera": {
            "id": current_camera_id,
            "name": current_camera_name,
            "connected": connected,
            "config_loaded": config_loaded,
            "config_error": config_error
        },

        "session": {
            "id": current_session_id,
            "status": current_session_status,
            "api_error": current_session_error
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
