import os
import shutil
import uuid
import logging
from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from typing import Dict

# Import the engine modules
try:
    from . import pitch_engine
    from . import harmony_engine
    from . import sample_engine
    from . import mix_engine
except ImportError:
    import pitch_engine
    import harmony_engine
    import sample_engine
    import mix_engine

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="VoxUp AI Harmony Server")

# Directory setup
BASE_TEMP_DIR = "tmp"
os.makedirs(BASE_TEMP_DIR, exist_ok=True)

# Serve generated audio files
app.mount("/audio", StaticFiles(directory="tmp"), name="audio")

@app.get("/")
async def root():
    return {
        "message": "VoxUp AI Harmony Server is running",
        "docs": "/docs",
        "health": "/health"
    }

@app.post("/generate-choir")
async def generate_choir(request: Request, audio: UploadFile = File(...)):
    """
    Receives a vocal recording and generates a full SATB choir arrangement.
    """

    if not audio.filename.lower().endswith((".wav", ".mp3", ".m4a")):
        raise HTTPException(
            status_code=400,
            detail="Invalid audio format. Please upload a WAV, MP3 or M4A file."
        )

    # Create session
    session_id = str(uuid.uuid4())
    session_dir = os.path.join(BASE_TEMP_DIR, session_id)
    os.makedirs(session_dir, exist_ok=True)

    input_path = os.path.join(session_dir, "lead.wav")

    try:

        logger.info(f"Session {session_id}: saving uploaded file")

        # Save uploaded file
        with open(input_path, "wb") as buffer:
            shutil.copyfileobj(audio.file, buffer)

        # ---------------------------
        # PIPELINE START
        # ---------------------------

        logger.info(f"Session {session_id}: extracting melody")

        melody_notes = pitch_engine.extract_melody(input_path)

        if not melody_notes:
            raise Exception("Could not detect melody in audio")

        logger.info(f"Session {session_id}: generating harmony")

        harmony_data = harmony_engine.generate_satb(melody_notes)

        logger.info(f"Session {session_id}: rendering voices")

        voice_paths = sample_engine.render_voices(
            harmony_data,
            output_dir=session_dir
        )

        # copy original vocal
        shutil.copy(
            input_path,
            os.path.join(session_dir, "lead_corrected.wav")
        )

        logger.info(f"Session {session_id}: mixing choir")

        mixes = mix_engine.create_mixes(input_dir=session_dir)

        # ---------------------------
        # PIPELINE END
        # ---------------------------

        # Build URLs accessible by Android app
        base_url = str(request.base_url).rstrip("/")
        response_data = {
            "lead": f"{base_url}/audio/{session_id}/lead_corrected.wav",
            "soprano": f"{base_url}/audio/{session_id}/soprano.wav",
            "alto": f"{base_url}/audio/{session_id}/alto.wav",
            "tenor": f"{base_url}/audio/{session_id}/tenor.wav",
            "bass": f"{base_url}/audio/{session_id}/bass.wav",
            "choir": f"{base_url}/audio/{session_id}/choir_mix.wav",
            "study": f"{base_url}/audio/{session_id}/study_mix.wav"
        }

        logger.info(f"Session {session_id}: choir generated successfully")

        return JSONResponse(content=response_data)

    except Exception as e:

        logger.error(f"Session {session_id}: error {str(e)}")

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


@app.get("/health")
async def health_check():

    return {
        "status": "ok",
        "service": "VoxUp AI Server"
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000
    )
