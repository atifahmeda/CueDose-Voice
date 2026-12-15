import os
from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs

# 1. Load your API key safely from the .env file
load_dotenv()
api_key = os.getenv("ELEVENLABS_API_KEY")

if not api_key:
    raise ValueError("API key not found! Make sure ELEVENLABS_API_KEY is saved in your .env file.")

# 2. Connect to ElevenLabs
client = ElevenLabs(api_key=api_key)

# 3. Tamil medication reminder text
# ("Hello. Now it is time to take your morning medicine. Take one white tablet with water.")
tamil_reminder = "வணக்கம். இப்போது உங்கள் காலை மருந்து சாப்பிடும் நேரம். ஒரு வெள்ளை மாத்திரையை தண்ணீருடன் எடுத்துக்கொள்ளுங்கள்."

print("Generating Tamil voice reminder...")

# 4. Send text to ElevenLabs and get the speech audio stream
audio = client.text_to_speech.convert(
    voice_id="21m00Tcm4TlvDq8ikWAM",  # Rachel (default ElevenLabs voice)
    model_id="eleven_multilingual_v2",  # Supports Tamil and other Indian languages
    text=tamil_reminder,
)

# 5. Save the audio chunks into an MP3 file
output_file = "reminder_ta.mp3"
with open(output_file, "wb") as f:
    for chunk in audio:
        if chunk:
            f.write(chunk)

print(f"Saved {output_file}! Playing audio now...")

# 6. Play the MP3 using your default Windows media player
os.startfile(output_file)