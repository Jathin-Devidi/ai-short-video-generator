import os
import sys
import json

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

load_dotenv()


class Scene(BaseModel):
    scene_number: int
    narration: str
    visual_prompt: str


def generate_storyboard(topic: str, scene_count: int = 4) -> list[dict]:
    topic = topic.strip()
    if not topic:
        raise ValueError("Topic cannot be empty")
    if scene_count not in (3, 4, 5):
        raise ValueError("Scene count must be 3, 4 or 5")

    # About 55 spoken words gives a video of roughly 20-25 seconds
    words_per_scene = 55 // scene_count

    prompt = f"""Write a storyboard for a short narrated video.
Topic: {topic}
Create exactly {scene_count} scenes that tell one connected story,
with a hook in the first scene and a clear ending in the last.
narration: about {words_per_scene} words, natural spoken English, no emojis.
visual_prompt: a detailed image description (subject, setting, lighting, style).
Use the same art style in every scene and describe recurring characters
the same way each time. No text or logos in the images."""

    client = genai.Client(
        api_key=os.getenv("GEMINI_API_KEY"),
        http_options=types.HttpOptions(timeout=60_000),  # milliseconds
    )
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite"),
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=list[Scene],
        ),
    )

    scenes = response.parsed
    if not scenes or len(scenes) != scene_count:
        raise RuntimeError("Gemini returned an unexpected result. Try again.")

    for number, scene in enumerate(scenes, start=1):
        scene.scene_number = number
    return [scene.model_dump() for scene in scenes]


if __name__ == "__main__":
    topic = sys.argv[1] if len(sys.argv) > 1 else "A day in the life of a raindrop"
    print(json.dumps(generate_storyboard(topic, 4), indent=2))