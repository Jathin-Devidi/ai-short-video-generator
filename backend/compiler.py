import json
import uuid
from pathlib import Path

import numpy as np
from moviepy import (AudioFileClip, CompositeVideoClip, VideoClip,
                     concatenate_audioclips, vfx)
from PIL import Image, ImageOps

BASE = Path(__file__).parent
OUTPUT_DIR = BASE / "outputs"
SIZE = (1280, 720)
FPS = 24
CROSSFADE = 0.6  # seconds that one scene blends into the next
SCALE = 1.2      # source is 20% larger than the frame, leaving room to move

# (zoom at start, zoom at end, horizontal position at start, at end)
MOTIONS = [
    (1.0, 1.2, 0.5, 0.5),  # slow zoom in
    (1.2, 1.0, 0.5, 0.5),  # slow zoom out
    (1.2, 1.2, 0.0, 1.0),  # pan right
    (1.2, 1.2, 1.0, 0.0),  # pan left
]


def animated_clip(image_path: str, duration: float, motion: tuple) -> VideoClip:
    """Turn a still image into a clip with smooth zoom or pan motion."""
    big = (int(SIZE[0] * SCALE), int(SIZE[1] * SCALE))
    with Image.open(image_path) as img:
        source = ImageOps.fit(img.convert("RGB"), big)
    z0, z1, x0, x1 = motion

    def make_frame(t):
        p = min(max(t / duration, 0), 1)
        p = p * p * (3 - 2 * p)  # ease in and out
        zoom = z0 + (z1 - z0) * p
        w, h = big[0] / zoom, big[1] / zoom
        left = (big[0] - w) * (x0 + (x1 - x0) * p)
        top = (big[1] - h) / 2
        frame = source.resize(SIZE, Image.BICUBIC, box=(left, top, left + w, top + h))
        return np.asarray(frame)

    return VideoClip(make_frame, duration=duration)


def compile_video(scenes: list[dict]) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output = OUTPUT_DIR / f"video_{uuid.uuid4().hex[:8]}.mp4"
    audios, clips = [], []
    final = None

    try:
        start = 0.0
        for index, scene in enumerate(scenes):
            audio = AudioFileClip(scene["audio_path"])
            audios.append(audio)
            last = index == len(scenes) - 1

            # Each picture runs a little past its narration so it can blend
            # into the next scene. The voiceover itself stays in order.
            duration = audio.duration + (0 if last else CROSSFADE)
            clip = animated_clip(scene["image_path"], duration, MOTIONS[index % len(MOTIONS)])
            effects = []
            if index > 0:
                effects.append(vfx.CrossFadeIn(CROSSFADE))
            if last:
                effects.append(vfx.FadeOut(0.6))
            clips.append(clip.with_effects(effects).with_start(start))
            start += audio.duration

        final = CompositeVideoClip(clips, size=SIZE).with_audio(concatenate_audioclips(audios))
        final.write_videofile(
            str(output),
            fps=FPS,
            codec="libx264",
            audio_codec="aac",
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