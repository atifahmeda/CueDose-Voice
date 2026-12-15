import os
import shutil
from typing import Optional
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from voice_service import (
    DEFAULT_VOICE_ID,
    clone_user_voice,
    generate_reminder_audio,
)

app = FastAPI(title="CueDose Voice API")

# Allow the frontend (on any localhost port or teammate's laptop) to connect freely
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "temp_uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


class SpeakRequest(BaseModel):
    text: str
    language: str = "ta"
    voice_id: Optional[str] = None


@app.get("/")
def health_check():
    return {"status": "online", "service": "CueDose Voice API"}


@app.post("/clone-voice")
async def api_clone_voice(
    file: UploadFile = File(...),
    voice_name: str = Form("CueDose Patient"),
):
    """
    Frontend sends the user's recorded prescription audio here.
    Returns a cloned voice_id (or safely falls back to the default voice if too short).
    """
    temp_path = os.path.join(UPLOAD_DIR, file.filename or "recording.webm")

    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        voice_id = clone_user_voice(temp_path, voice_name=voice_name)
        return {"voice_id": voice_id, "cloned": True}
    except Exception as e:
        print(f"[WARNING] Cloning failed ({e}), returning fallback voice_id.")
        return {
            "voice_id": DEFAULT_VOICE_ID,
            "cloned": False,
            "reason": str(e),
        }
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


@app.post("/speak")
def api_speak(req: SpeakRequest):
    """
    Frontend sends reminder text, language ('ta'), and voice_id.
    Returns the playable MP3 audio file directly.
    """
    active_voice = req.voice_id or DEFAULT_VOICE_ID
    mp3_path = generate_reminder_audio(
        text=req.text,
        language=req.language,
        voice_id=active_voice,
    )
    return FileResponse(mp3_path, media_type="audio/mpeg", filename=os.path.basename(mp3_path))