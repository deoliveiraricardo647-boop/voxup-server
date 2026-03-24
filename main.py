import os
import shutil
import uuid
import logging
from fastapi import FastAPI, UploadFile, File, Request, Form
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from engines.free_engine import harmony_engine as free_harmony
from engines.choir_engine import ChoirEngine
from engines import ai_voice_engine
from engines.rvc_engine import RVCEngine

# ==============================
# LOGGING
# ==============================
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="VoxUp AI Server")

# ==============================
# DIRECTORIES
# ==============================
UPLOADS_DIR = "/app/uploads"
OUTPUTS_DIR = "/app/outputs"
MODELS_DIR = "/app/models"  # ✅ CORRETO

os.makedirs(UPLOADS_DIR, exist_ok=True)
os.makedirs(OUTPUTS_DIR, exist_ok=True)

# 🔍 DEBUG CRÍTICO
logger.info(f"MODELS DIR: {MODELS_DIR}")
if os.path.exists(MODELS_DIR):
    logger.info(f"FILES IN MODELS: {os.listdir(MODELS_DIR)}")
else:
    logger.error("MODELS DIRECTORY NOT FOUND!")

# ==============================
# ENGINE INIT
# ==============================
choir_engine = ChoirEngine(MODELS_DIR)

rvc_engine = None
try:
    rvc_engine = RVCEngine(MODELS_DIR, OUTPUTS_DIR)
    logger.info("✅ RVC Engine initialized successfully")
except Exception as e:
    logger.error(f"❌ RVC Engine failed: {e}")
    rvc_engine = None

# ==============================
# STATIC FILES
# ==============================
app.mount("/outputs", StaticFiles(directory=OUTPUTS_DIR), name="outputs")
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")

# ==============================
# ROOT
# ==============================
@app.get("/")
async def root():
    return {
        "message": "VoxUp AI Server is running",
        "engines": ["FREE", "AI_BASIC", "AI_PRO", "AI_REAL"],
        "health": "/health"
    }

@app.get("/health")
async def health():
    return {"status": "ok"}

# ==============================
# FREE ENGINE
# ==============================
@app.post("/api/harmony")
async def free_engine_endpoint(
    request: Request,
    audio: UploadFile = File(...),
    recordingId: str = Form(...)
):
    try:
        uid = str(uuid.uuid4())
        input_filename = f"{uid}_{audio.filename}"
        input_path = os.path.join(UPLOADS_DIR, input_filename)

        with open(input_path, "wb") as buffer:
            shutil.copyfileobj(audio.file, buffer)

        result = free_harmony.generate_free_harmony(input_path, OUTPUTS_DIR, recordingId)

        base_url = str(request.base_url).rstrip("/")

        return JSONResponse(content={
            "recordingId": recordingId,
            "originalUrl": f"{base_url}/uploads/{input_filename}",
            "thirdUrl": f"{base_url}{result['thirdUrl']}",
            "fifthUrl": f"{base_url}{result['fifthUrl']}",
            "coralUrl": f"{base_url}{result['coralUrl']}"
        })

    except Exception as e:
        logger.error(f"FREE ERROR: {e}")
        return JSONResponse(status_code=500, content={"error": str(e)})

# ==============================
# AI BASIC
# ==============================
@app.post("/api/harmony-ai")
async def ai_basic(
    request: Request,
    audio: UploadFile = File(...),
    recordingId: str = Form(...)
):
    try:
        uid = str(uuid.uuid4())
        input_filename = f"ai_{uid}_{audio.filename}"
        input_path = os.path.join(UPLOADS_DIR, input_filename)

        with open(input_path, "wb") as buffer:
            shutil.copyfileobj(audio.file, buffer)

        autotuned_filename = f"{recordingId}_autotuned.wav"
        autotuned_path = os.path.join(OUTPUTS_DIR, autotuned_filename)

        shutil.copy(input_path, autotuned_path)

        results = choir_engine.generate_satb(autotuned_path, OUTPUTS_DIR, recordingId)

        base_url = str(request.base_url).rstrip("/")

        return JSONResponse(content={
            "soprano": f"{base_url}/outputs/{results['soprano']}",
            "alto": f"{base_url}/outputs/{results['alto']}",
            "tenor": f"{base_url}/outputs/{results['tenor']}",
            "bass": f"{base_url}/outputs/{results['bass']}",
            "choir": f"{base_url}/outputs/{results['soprano']}",
            "autotuned": f"{base_url}/outputs/{autotuned_filename}",
            "study": f"{base_url}/uploads/{input_filename}"
        })

    except Exception as e:
        logger.error(f"AI BASIC ERROR: {e}")
        return JSONResponse(status_code=500, content={"error": str(e)})

# ==============================
# AI PRO
# ==============================
@app.post("/api/harmony-ai-pro")
async def ai_pro(
    request: Request,
    audio: UploadFile = File(...),
    recordingId: str = Form(...)
):
    try:
        uid = str(uuid.uuid4())
        input_filename = f"pro_{uid}_{audio.filename}"
        input_path = os.path.join(UPLOADS_DIR, input_filename)

        with open(input_path, "wb") as buffer:
            shutil.copyfileobj(audio.file, buffer)

        results = ai_voice_engine.generate_ai_choir(input_path, OUTPUTS_DIR, recordingId)

        base_url = str(request.base_url).rstrip("/")

        return JSONResponse(content={
            "soprano": f"{base_url}/outputs/{results['soprano']}",
            "alto": f"{base_url}/outputs/{results['alto']}",
            "tenor": f"{base_url}/outputs/{results['tenor']}",
            "bass": f"{base_url}/outputs/{results['bass']}",
            "choir": f"{base_url}/outputs/{results['choir']}",
            "study": f"{base_url}/uploads/{input_filename}"
        })

    except Exception as e:
        logger.error(f"AI PRO ERROR: {e}")
        return JSONResponse(status_code=500, content={"error": str(e)})

# ==============================
# AI REAL (RVC)
# ==============================
@app.post("/api/harmony-ai-real")
async def ai_real(
    request: Request,
    audio: UploadFile = File(...),
    recordingId: str = Form(...)
):
    if rvc_engine is None:
        return JSONResponse(
            status_code=503,
            content={"error": "RVC Engine not initialized. Check logs."}
        )

    try:
        uid = str(uuid.uuid4())
        input_filename = f"real_{uid}_{audio.filename}"
        input_path = os.path.join(UPLOADS_DIR, input_filename)

        with open(input_path, "wb") as buffer:
            shutil.copyfileobj(audio.file, buffer)

        results = rvc_engine.generate_satb(input_path, recordingId)

        base_url = str(request.base_url).rstrip("/")

        return JSONResponse(content={
            "soprano": f"{base_url}/outputs/{results['soprano']}",
            "alto": f"{base_url}/outputs/{results['alto']}",
            "tenor": f"{base_url}/outputs/{results['tenor']}",
            "bass": f"{base_url}/outputs/{results['bass']}",
            "choir": f"{base_url}/outputs/{results['choir']}",
            "study": f"{base_url}/uploads/{input_filename}"
        })

    except Exception as e:
        logger.error(f"AI REAL ERROR: {e}")
        return JSONResponse(status_code=500, content={"error": str(e)})

# ==============================
# RUN
# ==============================
if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
