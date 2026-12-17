import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymongo import DESCENDING, MongoClient

load_dotenv()

client = MongoClient(os.getenv("MONGODB_URI") or "mongodb://localhost:27017",
                     serverSelectionTimeoutMS=5000)
videos = client["short_video_studio"]["videos"]


def save_video(user_id: int, topic: str, voice: str, scenes: list[dict], video_url: str):
    videos.insert_one({
        "user_id": user_id,
        "topic": topic,
        "voice": voice,
        "scenes": scenes,
        "video_url": video_url,
        "created_at": datetime.now(timezone.utc),
    })


def list_videos(user_id: int) -> list[dict]:
    items = []
    for doc in videos.find({"user_id": user_id}).sort("created_at", DESCENDING).limit(30):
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