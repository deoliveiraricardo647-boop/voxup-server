# Using Python 3.8 as it is more stable for fairseq/RVC dependencies
FROM python:3.8-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    git \
    build-essential \
    libsndfile1 \
    pkg-config \
    libgoogle-perftools-dev \
    && rm -rf /var/lib/apt/lists/*

# Fix pip version to maintain compatibility with older setup.py in dependencies
RUN pip install "pip<23" setuptools wheel

# Install PyTorch CPU first to avoid heavy GPU installs
RUN pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu

# Install remaining requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Clone RVC Core
RUN git clone https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI.git /app/rvc

# Ensure RVC is treated as a package and available in PYTHONPATH
RUN touch /app/rvc/__init__.py
ENV PYTHONPATH="${PYTHONPATH}:/app:/app/rvc:/app/rvc/infer"

# Copy project files
COPY engines /app/engines
COPY models /app/models
COPY main.py /app/main.py

# Create necessary directories
RUN mkdir -p uploads outputs models

EXPOSE 8080

# Run with Uvicorn, respecting PORT env var for Cloud Run
CMD ["sh","-c","uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080}"]
