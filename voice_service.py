import hashlib
import os
import requests
from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs

# Load API key from .env
load_dotenv()
API_KEY = os.getenv("ELEVENLABS_API_KEY")
client = ElevenLabs(api_key=API_KEY)

# Fallback voice if no user recording is provided or if the clip is too short
DEFAULT_VOICE_ID = "21m00Tcm4TlvDq8ikWAM"
CACHE_DIR = "audio_cache"


def clone_user_voice(audio_file_path: str, voice_name: str = "CueDose User") -> str:
    """
    Uploads the user's recorded prescription audio (.mp3, .wav, .m4a, .webm)
    to ElevenLabs Instant Voice Cloning and returns their custom voice_id.
    """
    if not os.path.exists(audio_file_path):
        raise FileNotFoundError(f"Recording not found: {audio_file_path}")

    url = "https://api.elevenlabs.io/v1/voices/add"
    headers = {"xi-api-key": API_KEY}
    data = {
        "name": voice_name,
        "description": "CueDose user voice cloned from prescription recording",
    }

    with open(audio_file_path, "rb") as audio_file:
        files = {"files": (os.path.basename(audio_file_path), audio_file)}
        response = requests.post(url, headers=headers, data=data, files=files)

    if response.status_code != 200:
        raise RuntimeError(f"Voice cloning failed ({response.status_code}): {response.text}")

    voice_id = response.json()["voice_id"]
    print(f"[CLONED] Created custom voice '{voice_name}' -> voice_id: {voice_id}")
    return voice_id


def generate_reminder_audio(
    text: str,
    language: str = "ta",
    voice_id: str = DEFAULT_VOICE_ID,
) -> str:
    """
    Generates speech audio for a medication reminder in the user's voice_id
    and caches it locally. Returns the file path to the MP3.
    """
    os.makedirs(CACHE_DIR, exist_ok=True)

    # Unique filename based on voice_id, language, and exact reminder text
    unique_key = f"{voice_id}:{language}:{text}".encode("utf-8")
    text_hash = hashlib.md5(unique_key).hexdigest()[:12]
    file_path = os.path.join(CACHE_DIR, f"{language}_{text_hash}.mp3")

    if os.path.exists(file_path):
        print(f"[CACHE HIT] Reusing existing audio: {file_path}")
        return file_path

    print(f"[API CALL] Generating new {language} audio via ElevenLabs...")
    audio = client.text_to_speech.convert(
        voice_id=voice_id,
        model_id="eleven_multilingual_v2",
        text=text,
    )

    with open(file_path, "wb") as f:
        for chunk in audio:
            if chunk:
                f.write(chunk)

    print(f"[SAVED] Cached new audio at: {file_path}")
    return file_path


if __name__ == "__main__":
    sample_recording = "user_sample.mp3"
    sample_text = "வணக்கம். இப்போது உங்கள் காலை மருந்து சாப்பிடும் நேரம். ஒரு வெள்ளை மாத்திரையை தண்ணீருடன் எடுத்துக்கொள்ளுங்கள்."

    # 1. If a user recording is present, clone it; otherwise fall back safely
    active_voice_id = DEFAULT_VOICE_ID
    if os.path.exists(sample_recording):
        try:
            active_voice_id = clone_user_voice(sample_recording, voice_name="CueDose Patient")
        except Exception as e:
            print(f"[WARNING] Cloning skipped ({e}), using fallback voice.")
    else:
        print("[INFO] No user_sample.mp3 found yet, testing with default voice...")

    # 2. First run: generates & caches MP3 in the active voice
    path1 = generate_reminder_audio(sample_text, language="ta", voice_id=active_voice_id)

    # 3. Second run: skips the API and returns the cached MP3 immediately
    path2 = generate_reminder_audio(sample_text, language="ta", voice_id=active_voice_id)

    os.startfile(path2)