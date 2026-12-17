import asyncio
import os
import uuid
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from assets import VISUAL_DIR, VOICES, generate_assets, generate_image
from auth import router as auth_router, current_user, user_from_token
from compiler import OUTPUT_DIR, compile_video
from history import get_profile, list_videos, restore_media, save_profile, save_video, store_media
from storyboard import Scene, generate_storyboard

app = FastAPI(title="AI Short-Video Generator")
app.include_router(auth_router)
logged_in = [Depends(current_user)]


@app.middleware("http")
async def protect_media(request: Request, call_next):
    if request.method != "OPTIONS" and request.url.path.startswith("/media/"):
        token = request.cookies.get("session") or request.query_params.get("token")
        if not user_from_token(token):
            return JSONResponse({"detail": "Please log in"}, status_code=401)
    return await call_next(request)


cors_origins = [o.strip().rstrip("/") for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
if cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


MEDIA_DIRS = {"visuals": VISUAL_DIR, "outputs": OUTPUT_DIR}
for folder in MEDIA_DIRS.values():
    folder.mkdir(parents=True, exist_ok=True)


@app.get("/media/{kind}/{filename}")
def serve_media(kind: str, filename: str):
    folder = MEDIA_DIRS.get(kind)
    if not folder or Path(filename).name != filename:
        raise HTTPException(404, "Not found")
    path = folder / filename
    if not path.is_file():
        try:
            if not restore_media(kind, filename, path):
                raise HTTPException(404, "Not found")
        except HTTPException:
            raise
        except Exception as error:
            print("Media restore failed:", error)
            raise HTTPException(404, "Not found")
    return FileResponse(path)

jobs: dict[str, dict] = {}  # cleared when the server restarts
MAX_JOBS = 100


def prune_jobs():
    """Keep finished jobs bounded so long-running servers do not leak memory."""
    if len(jobs) <= MAX_JOBS:
        return
    finished = [jid for jid, job in jobs.items() if job["status"] in ("done", "error")]
    for jid in finished[: len(jobs) - MAX_JOBS]:
        jobs.pop(jid, None)


class StoryboardRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=300)
    scene_count: int = Field(ge=3, le=5)


class PreviewRequest(BaseModel):
    visual_prompt: str = Field(min_length=3, max_length=1000)


class RenderRequest(BaseModel):
    scenes: list[Scene] = Field(min_length=3, max_length=5)
    voice: str
    topic: str = Field(default="", max_length=300)


@app.get("/api/voices", dependencies=logged_in)
def voices():
    return VOICES


@app.post("/api/storyboard", dependencies=logged_in)
def storyboard(body: StoryboardRequest):
    try:
        return generate_storyboard(body.topic, body.scene_count)
    except Exception as error:
        raise HTTPException(502, f"Script generation failed: {error}")


@app.post("/api/preview", dependencies=logged_in)
def preview(body: PreviewRequest):
    try:
        path = generate_image(body.visual_prompt)
    except Exception as error:
        raise HTTPException(502, str(error))
    try:
        store_media("visuals", path)
    except Exception as error:
        print("Visual backup failed:", error)
    return {"image_url": f"/media/visuals/{path.name}"}


async def run_render(job_id: str, scenes: list[dict], voice: str, topic: str, user_id: int, email: str = ""):
    job = jobs[job_id]
    try:
        results = []
        for index, scene in enumerate(scenes, start=1):
            job["message"] = f"Scene {index} of {len(scenes)}"
            results += await generate_assets([scene], voice)

        job.update(status="rendering", message="Rendering MP4")
        path = await asyncio.to_thread(compile_video, results)
        video_url = f"/media/outputs/{path.name}"

        saved = [{
            "scene_number": r["scene_number"],
            "narration": r["narration"],
            "visual_prompt": r["visual_prompt"],
            "image": f"/media/visuals/{Path(r['image_path']).name}",
        } for r in results]
        warning = ""
        try:
            await asyncio.to_thread(store_media, "outputs", path)
            for r in results:
                await asyncio.to_thread(store_media, "visuals", Path(r["image_path"]))
            await asyncio.to_thread(save_video, user_id, topic, voice, saved, video_url, email)
        except Exception as error:
            print("History not saved:", error)
            warning = "Video is ready, but it could not be saved to history."

        job.update(status="done", message="Done", video_url=video_url, warning=warning)
    except Exception as error:
        job.update(status="error", message=str(error) or type(error).__name__)


@app.post("/api/render")
def render(body: RenderRequest, tasks: BackgroundTasks, user: dict = Depends(current_user)):
    if body.voice not in VOICES.values():
        raise HTTPException(400, "Unknown voice")
    if any(not s.narration.strip() or not s.visual_prompt.strip() for s in body.scenes):
        raise HTTPException(400, "Narration and visual prompt cannot be empty")

    prune_jobs()
    job_id = uuid.uuid4().hex
    jobs[job_id] = {"status": "assets", "message": "Starting", "owner": user["id"]}
    tasks.add_task(run_render, job_id, [s.model_dump() for s in body.scenes],
                   body.voice, body.topic.strip(), user["id"], user["email"])
    return {"job_id": job_id}


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str, user: dict = Depends(current_user)):
    job = jobs.get(job_id)
    if not job or job["owner"] != user["id"]:
        raise HTTPException(404, "Job not found")
    return job


@app.get("/api/history")
def history(user: dict = Depends(current_user)):
    try:
        return list_videos(user["id"], user["email"])
    except Exception as error:
        print("History unavailable:", error)
        raise HTTPException(503, "Could not load history. Check your MongoDB connection.")


class ProfileDetails(BaseModel):
    name: str = Field(default="", max_length=80)
    dob: str = Field(default="", pattern=r"^(\d{4}-\d{2}-\d{2})?$")
    profession: str = Field(default="", max_length=80)
    location: str = Field(default="", max_length=80)
    bio: str = Field(default="", max_length=300)


@app.get("/api/profile")
def read_profile(user: dict = Depends(current_user)):
    try:
        return get_profile(user["id"])
    except Exception as error:
        print("Profile unavailable:", error)
        raise HTTPException(503, "Could not load your profile. Check your MongoDB connection.")


@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/api/profile")
def update_profile(body: ProfileDetails, user: dict = Depends(current_user)):
    try:
        save_profile(user["id"], body.model_dump())
    except Exception as error:
        print("Profile not saved:", error)
        raise HTTPException(503, "Could not save your profile. Check your MongoDB connection.")
    return body


DIST_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if DIST_DIR.is_dir():
    if (DIST_DIR / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=DIST_DIR / "assets"), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith(("api/", "media/")):
            raise HTTPException(404, "Not found")
        dist_root = DIST_DIR.resolve()
        candidate = (dist_root / full_path).resolve()
        if full_path and candidate.is_relative_to(dist_root) and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(dist_root / "index.html")