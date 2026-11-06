import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
CAMERA_ENGINE_API_KEY = os.getenv("CAMERA_ENGINE_API_KEY")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not configured")


if not CAMERA_ENGINE_API_KEY:
    raise RuntimeError("CAMERA_ENGINE_API_KEY is not configured")