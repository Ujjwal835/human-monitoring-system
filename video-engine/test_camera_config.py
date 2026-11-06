from camera_config import fetch_enabled_camera


camera = fetch_enabled_camera()

print("Camera configuration retrieved successfully")
print("Camera ID:", camera["camera_id"])
print("Camera name:", camera["name"])
print("Source type:", camera["source_type"])
print("Stream URL available:", bool(camera["source_uri"]))
print("Settings:", camera["settings"])