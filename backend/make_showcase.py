import shutil
from pathlib import Path

from assets import generate_image

TARGET = Path(__file__).parent.parent / "frontend" / "public" / "showcase"
STYLE = "photorealistic nature photography, natural light, sharp detail, no text"
SCENES = {
    "mountain": "a misty mountain lake at sunrise with pine trees",
    "forest": "sunbeams through a green forest with a small stream",
    "coast": "a golden sunset over ocean waves and coastal rocks",
}

TARGET.mkdir(parents=True, exist_ok=True)
for name, subject in SCENES.items():
    shutil.copy(generate_image(f"{subject}, {STYLE}"), TARGET / f"{name}.jpg")
    print("Saved", name)