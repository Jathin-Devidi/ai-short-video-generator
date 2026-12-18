import asyncio
import hashlib
import io
import os
import re
from pathlib import Path
from urllib.parse import quote

import edge_tts
import requests
from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image

load_dotenv()

BASE = Path(__file__).parent
AUDIO_DIR = BASE / "temp" / "audio"
VISUAL_DIR = BASE / "temp" / "visuals"
PEXELS_URL = "https://api.pexels.com/v1/videos/search"
PIXABAY_URL = "https://pixabay.com/api/videos/"
MAX_DOWNLOAD = 100 * 1024 * 1024  # bytes

VOICES = {
    "Aria (US, female)": "en-US-AriaNeural",
    "Guy (US, male)": "en-US-GuyNeural",
    "Sonia (UK, female)": "en-GB-SoniaNeural",
    "Neerja (India, female)": "en-IN-NeerjaNeural",
    "Prabhat (India, male)": "en-IN-PrabhatNeural",
}

STYLE_WORDS = {
    "cinematic", "photorealistic", "realistic", "hyper", "detailed", "lighting",
    "style", "animation", "high", "quality", "ultra", "stunning", "beautiful",
    "with", "and", "the", "a", "an", "of", "in", "on", "at", "for", "from",
}


def file_key(*parts: str) -> str:
    """Same input gives the same filename, so unchanged assets are reused."""
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:16]


def stock_provider() -> str | None:
    """Which free stock-video service has a key in .env."""
    if os.getenv("PIXABAY_API_KEY"):
        return "pixabay"
    if os.getenv("PEXELS_API_KEY"):
        return "pexels"
    return None


async def generate_audio(text: str, voice: str) -> Path:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    path = AUDIO_DIR / f"{file_key(text, voice)}.mp3"
    if path.exists():
        return path

    partial = path.with_suffix(".part")
    speech = edge_tts.Communicate(text, voice)
    await asyncio.wait_for(speech.save(str(partial)), timeout=60)
    partial.rename(path)
    return path


def generate_image(prompt: str, attempts: int = 3) -> Path:
    VISUAL_DIR.mkdir(parents=True, exist_ok=True)
    path = VISUAL_DIR / f"{file_key(prompt)}.jpg"
    if path.exists():
        return path

    for attempt in range(1, attempts + 1):
        try:
            r = requests.get(
                f"https://gen.pollinations.ai/image/{quote(prompt, safe='')}",
                params={"model": "flux", "width": 1280, "height": 720},
                headers={"Authorization": f"Bearer {os.getenv('POLLINATIONS_API_KEY')}"},
                timeout=90,
            )
            r.raise_for_status()
            Image.open(io.BytesIO(r.content)).convert("RGB").save(path, "JPEG")
            return path
        except (requests.RequestException, OSError) as error:
            status = getattr(getattr(error, "response", None), "status_code", None)
            # A bad key or empty balance will not fix itself by retrying
            if status in (401, 402, 403) or attempt == attempts:
                raise RuntimeError(f"Image generation failed: {error}") from error
            print(f"Retrying image ({attempt}/{attempts})...")


def search_query(prompt: str) -> str:
    """Turn a long visual prompt into 2-4 keywords for stock footage."""
    try:
        client = genai.Client(
            api_key=os.getenv("GEMINI_API_KEY"),
            http_options=types.HttpOptions(timeout=30_000),
        )
        reply = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            contents=("Give 2 to 4 plain English keywords to search a stock video "
                      "library for this scene. Name the main subject and setting "
                      "only. Reply with the keywords only, no punctuation.\n\n"
                      f"Scene: {prompt}"),
        )
        words = re.sub(r"[^A-Za-z ]", " ", reply.text or "").split()
        if words:
            return " ".join(words[:5])
    except Exception as error:
        print("Keyword search fell back to simple extraction:", error)

    words = [w for w in re.sub(r"[^A-Za-z ]", " ", prompt).split()
             if w.lower() not in STYLE_WORDS and len(w) > 2]
    return " ".join(words[:4]) or "nature"


def pexels_candidates(query: str) -> list[dict]:
    r = requests.get(
        PEXELS_URL, headers={"Authorization": os.getenv("PEXELS_API_KEY", "")}, timeout=30,
        params={"query": query, "orientation": "landscape", "size": "medium", "per_page": 15},
    )
    r.raise_for_status()
    found = []
    for video in r.json().get("videos", []):
        files = [f for f in video.get("video_files", [])
                 if f.get("file_type") == "video/mp4" and f.get("link") and (f.get("width") or 0) >= 1280]
        if files:
            pick = min(files, key=lambda f: f["width"])  # smallest HD file
            found.append({"link": pick["link"], "thumb": video.get("image"),
                          "duration": video.get("duration", 0)})
    return found


def pixabay_candidates(query: str) -> list[dict]:
    r = requests.get(
        PIXABAY_URL, timeout=30,
        params={"key": os.getenv("PIXABAY_API_KEY", ""), "q": query,
                "per_page": 20, "min_width": 1280, "safesearch": "true"},
    )
    r.raise_for_status()
    found = []
    for hit in r.json().get("hits", []):
        sizes = [v for v in (hit.get("videos") or {}).values()
                 if v.get("url") and 1280 <= (v.get("width") or 0) <= 1920
                 and (v.get("width") or 0) > (v.get("height") or 0)]
        if sizes:
            pick = min(sizes, key=lambda v: v["width"])  # smallest HD file
            found.append({"link": pick["url"], "thumb": pick.get("thumbnail"),
                          "duration": hit.get("duration", 0)})
    return found


def fetch_stock_clip(prompt: str) -> tuple[Path, Path]:
    """Download a stock video that matches the scene, plus a thumbnail."""
    VISUAL_DIR.mkdir(parents=True, exist_ok=True)
    key = file_key("stock", prompt)
    video_path, thumb_path = VISUAL_DIR / f"{key}.mp4", VISUAL_DIR / f"{key}.jpg"
    if video_path.exists() and thumb_path.exists():
        return video_path, thumb_path

    query = search_query(prompt)
    search = pixabay_candidates if stock_provider() == "pixabay" else pexels_candidates
    clips = [c for c in search(query) if c["duration"] >= 3 and c["thumb"]]
    if not clips:
        raise RuntimeError(f"No stock footage found for '{query}'")
    clip = clips[0]

    partial = video_path.with_suffix(".part")
    size = 0
    with requests.get(clip["link"], stream=True, timeout=120) as download:
        download.raise_for_status()
        with open(partial, "wb") as out:
            for chunk in download.iter_content(1024 * 256):
                size += len(chunk)
                if size > MAX_DOWNLOAD:
                    raise RuntimeError("Stock clip is too large")
                out.write(chunk)
    partial.replace(video_path)

    thumb = requests.get(clip["thumb"], timeout=30)
    thumb.raise_for_status()
    Image.open(io.BytesIO(thumb.content)).convert("RGB").save(thumb_path, "JPEG")
    return video_path, thumb_path


def generate_preview(prompt: str) -> Path:
    """Preview image for a scene: the stock clip's thumbnail, or an AI image."""
    if stock_provider():
        try:
            return fetch_stock_clip(prompt)[1]
        except Exception as error:
            print("Stock preview failed, using AI image:", error)
    return generate_image(prompt)


async def generate_assets(scenes: list[dict], voice: str) -> list[dict]:
    results = []
    for scene in scenes:
        print(f"Scene {scene['scene_number']}...")
        audio = await generate_audio(scene["narration"], voice)
        item = {**scene, "audio_path": str(audio)}

        clip = None
        if stock_provider():
            try:
                clip = await asyncio.to_thread(fetch_stock_clip, scene["visual_prompt"])
            except Exception as error:
                print("Stock footage failed, using an animated image:", error)
        if clip:
            item.update(video_path=str(clip[0]), image_path=str(clip[1]))
        else:
            image = await asyncio.to_thread(generate_image, scene["visual_prompt"])
            item["image_path"] = str(image)
        results.append(item)
    return results