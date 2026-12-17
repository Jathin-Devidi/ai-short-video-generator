import os
from datetime import datetime, timezone
from pathlib import Path

import gridfs
from dotenv import load_dotenv
from pymongo import DESCENDING, MongoClient

load_dotenv()

client = MongoClient(os.getenv("MONGODB_URI") or "mongodb://localhost:27017",
                     serverSelectionTimeoutMS=5000)
db = client["short_video_studio"]
videos = db["videos"]
fs = gridfs.GridFS(db)


def store_media(kind: str, path: Path):
    """Persist a generated visual or video file in MongoDB GridFS."""
    key = f"{kind}/{path.name}"
    if fs.exists({"filename": key}):
        return
    with path.open("rb") as f:
        fs.put(f, filename=key)


def restore_media(kind: str, filename: str, dest: Path) -> bool:
    """Restore a media file from MongoDB GridFS to local disk if present."""
    grid_file = fs.find_one({"filename": f"{kind}/{filename}"})
    if not grid_file:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with tmp.open("wb") as f:
        f.write(grid_file.read())
    tmp.replace(dest)
    return True


def save_video(user_id: int, topic: str, voice: str, scenes: list[dict], video_url: str, email: str = ""):
    doc = {
        "user_id": user_id,
        "topic": topic,
        "voice": voice,
        "scenes": scenes,
        "video_url": video_url,
        "created_at": datetime.now(timezone.utc),
    }
    if email:
        doc["email"] = email.lower()
    videos.insert_one(doc)


def list_videos(user_id: int, email: str = "") -> list[dict]:
    query = {"$or": [{"user_id": user_id}, {"email": email.lower()}]} if email else {"user_id": user_id}
    items = []
    for doc in videos.find(query).sort("created_at", DESCENDING).limit(30):
        doc["id"] = str(doc.pop("_id"))
        created = doc.get("created_at")
        doc["created_at"] = (
            created.strftime("%Y-%m-%dT%H:%M:%SZ")
            if hasattr(created, "strftime")
            else str(created or "")
        )
        items.append(doc)
    return items


profiles = client["short_video_studio"]["profiles"]


def get_profile(user_id: int) -> dict:
    return profiles.find_one({"_id": user_id}, {"_id": 0}) or {}


def save_profile(user_id: int, details: dict):
    profiles.update_one({"_id": user_id}, {"$set": details}, upsert=True)