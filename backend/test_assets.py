import asyncio
import json
from pathlib import Path

from assets import generate_assets
from storyboard import generate_storyboard


async def main():
    scenes = generate_storyboard("Why octopuses have three hearts", 3)
    results = await generate_assets(scenes, "en-US-AriaNeural")
    Path("temp/scenes.json").write_text(json.dumps(results, indent=2))
    print("Done. Saved temp/scenes.json")


asyncio.run(main())