import os
from pathlib import Path

import requests
from dotenv import load_dotenv


# Resolve project root independently of the working directory.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Load environment variables from project root.
load_dotenv(PROJECT_ROOT / ".env")

API_BASE_URL = "http://127.0.0.1:8000"
CAMERA_CONFIG_ENDPOINT = f"{API_BASE_URL}/internal/v1/cameras"

API_KEY = os.getenv("CAMERA_ENGINE_API_KEY")


def fetch_enabled_camera():
    """
    Fetch the enabled camera configuration from FastAPI.

    This initial implementation intentionally supports
    exactly one enabled camera.
    """

    if not API_KEY:
        raise RuntimeError(
            "CAMERA_ENGINE_API_KEY is not configured"
        )

    headers = {
        "X-Engine-API-Key": API_KEY
    }

    session = requests.Session()

    # Bypass corporate proxy for local API communication.
    session.trust_env = False

    try:
        response = session.get(
            CAMERA_CONFIG_ENDPOINT,
            headers=headers,
            timeout=10,
        )

        response.raise_for_status()

        cameras = response.json()

    except requests.RequestException as exc:
        raise RuntimeError(
            f"Unable to retrieve camera configuration: {exc}"
        ) from exc

    except ValueError as exc:
        raise RuntimeError(
            "Camera API returned invalid JSON"
        ) from exc

    finally:
        session.close()

    if not isinstance(cameras, list):
        raise RuntimeError(
            "Unexpected camera API response format"
        )

    if len(cameras) == 0:
        raise RuntimeError(
            "No enabled cameras found in the database"
        )

    if len(cameras) > 1:
        raise RuntimeError(
            "Multiple enabled cameras found. "
            "Single-camera mode supports only one camera."
        )

    camera = cameras[0]

    required_fields = [
        "camera_id",
        "name",
        "source_type",
        "source_uri",
    ]

    for field in required_fields:
        if not camera.get(field):
            raise RuntimeError(
                f"Camera configuration is missing: {field}"
            )

    return camera



def start_camera_session(camera_uuid, session_uuid):
    """Register a new camera session with the backend."""

    if not API_KEY:
        raise RuntimeError("CAMERA_ENGINE_API_KEY is not configured")

    endpoint = (
        f"{API_BASE_URL}/internal/v1/cameras/"
        f"{camera_uuid}/sessions"
    )

    session = requests.Session()
    session.trust_env = False

    try:
        response = session.post(
            endpoint,
            headers={"X-Engine-API-Key": API_KEY},
            json={"session_id": str(session_uuid)},
            timeout=10,
        )
        response.raise_for_status()
        return response.json()

    except requests.RequestException as exc:
        raise RuntimeError(
            f"Unable to start camera session: {exc}"
        ) from exc

    finally:
        session.close()


def close_camera_session(session_uuid):
    """Close an existing camera session."""

    if not API_KEY:
        raise RuntimeError("CAMERA_ENGINE_API_KEY is not configured")

    endpoint = (
        f"{API_BASE_URL}/internal/v1/sessions/"
        f"{session_uuid}/close"
    )

    session = requests.Session()
    session.trust_env = False

    try:
        response = session.post(
            endpoint,
            headers={"X-Engine-API-Key": API_KEY},
            timeout=10,
        )
        response.raise_for_status()
        return response.json()

    except requests.RequestException as exc:
        raise RuntimeError(
            f"Unable to close camera session: {exc}"
        ) from exc

    finally:
        session.close()
