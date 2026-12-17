import asyncio
import hashlib
import io
import os
from pathlib import Path
from urllib.parse import quote

import edge_tts
import requests
from dotenv import load_dotenv
from PIL import Image

load_dotenv()

BASE = Path(__file__).parent
AUDIO_DIR = BASE / "temp" / "audio"
VISUAL_DIR = BASE / "temp" / "visuals"

VOICES = {
    "Aria (US, female)": "en-US-AriaNeural",
    "Guy (US, male)": "en-US-GuyNeural",
    "Sonia (UK, female)": "en-GB-SoniaNeural",
    "Neerja (India, female)": "en-IN-NeerjaNeural",
    "Prabhat (India, male)": "en-IN-PrabhatNeural",
}


def file_key(*parts: str) -> str:
    """Same input gives the same filename, so unchanged assets are reused."""
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:16]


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

    api_key = os.getenv("POLLINATIONS_API_KEY")
    if not api_key:
        raise RuntimeError("POLLINATIONS_API_KEY is not set")

    for attempt in range(1, attempts + 1):
        try:
            r = requests.get(
                f"https://gen.pollinations.ai/image/{quote(prompt, safe='')}",
                params={"model": "flux", "width": 1280, "height": 720},
                headers={"Authorization": f"Bearer {api_key}"},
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


async def generate_assets(scenes: list[dict], voice: str) -> list[dict]:
    results = []
    for scene in scenes:
        print(f"Scene {scene['scene_number']}...")
        audio = await generate_audio(scene["narration"], voice)
        image = await asyncio.to_thread(generate_image, scene["visual_prompt"])
        results.append({**scene, "audio_path": str(audio), "image_path": str(image)})
    return results