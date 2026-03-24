from fastapi import FastAPI, UploadFile, File
from fastapi.staticfiles import StaticFiles
import shutil
import os
import librosa
import soundfile as sf
import numpy as np
import uuid

app = FastAPI()

# criar pastas se não existirem
os.makedirs("uploads", exist_ok=True)
os.makedirs("outputs", exist_ok=True)

# expor arquivos para acesso via URL
app.mount("/outputs", StaticFiles(directory="outputs"), name="outputs")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


@app.get("/")
def root():
    return {"status": "VoxUp AI Server Running"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/generate-choir")
async def generate_choir(audio: UploadFile = File(...)):

    uid = str(uuid.uuid4())

    input_path = f"uploads/{uid}_{audio.filename}"

    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(audio.file, buffer)

    # carregar áudio
    y, sr = librosa.load(input_path, sr=None)

    # gerar vozes
    soprano = librosa.effects.pitch_shift(y, sr=sr, n_steps=7)
    alto = librosa.effects.pitch_shift(y, sr=sr, n_steps=3)
    tenor = librosa.effects.pitch_shift(y, sr=sr, n_steps=-3)
    bass = librosa.effects.pitch_shift(y, sr=sr, n_steps=-7)

    soprano_path = f"outputs/{uid}_soprano.wav"
    alto_path = f"outputs/{uid}_alto.wav"
    tenor_path = f"outputs/{uid}_tenor.wav"
    bass_path = f"outputs/{uid}_bass.wav"
    choir_path = f"outputs/{uid}_choir.wav"

    # salvar arquivos
    sf.write(soprano_path, soprano, sr)
    sf.write(alto_path, alto, sr)
    sf.write(tenor_path, tenor, sr)
    sf.write(bass_path, bass, sr)

    # gerar coral completo
    choir = (soprano + alto + tenor + bass) / 4
    sf.write(choir_path, choir, sr)

    return {
        "soprano": soprano_path,
        "alto": alto_path,
        "tenor": tenor_path,
        "bass": bass_path,
        "choir": choir_path,
        "study": input_path
    }