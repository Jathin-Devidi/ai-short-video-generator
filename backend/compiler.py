import json
import uuid
from pathlib import Path

import numpy as np
from moviepy import AudioFileClip, ImageClip, concatenate_videoclips, vfx
from PIL import Image, ImageOps

BASE = Path(__file__).parent
OUTPUT_DIR = BASE / "outputs"
SIZE = (1280, 720)
FADE = 0.4  # seconds


def compile_video(scenes: list[dict]) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output = OUTPUT_DIR / f"video_{uuid.uuid4().hex[:8]}.mp4"
    audios, clips = [], []
    final = None

    try:
        for scene in scenes:
            audio = AudioFileClip(scene["audio_path"])
            audios.append(audio)

            # Crop and resize so every image fills the frame without stretching
            with Image.open(scene["image_path"]) as img:
                frame = np.array(ImageOps.fit(img.convert("RGB"), SIZE))

            fade = min(FADE, audio.duration / 2)
            clip = (
                ImageClip(frame)
                .with_duration(audio.duration)  # visual matches narration
                .with_audio(audio)
                .with_effects([vfx.FadeIn(fade), vfx.FadeOut(fade)])
            )
            clips.append(clip)

        final = concatenate_videoclips(clips)
        final.write_videofile(
            str(output),
            fps=24,
            codec="libx264",
            audio_codec="aac",
            preset="ultrafast",
            threads=2,
            logger=None,
            temp_audiofile_path=str(OUTPUT_DIR),
            ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"],
        )
    finally:
        if final:
            final.close()
        for item in clips + audios:
            item.close()

    return output


if __name__ == "__main__":
    scenes = json.loads((BASE / "temp" / "scenes.json").read_text())
    print("Saved:", compile_video(scenes))