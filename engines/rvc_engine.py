import os
import sys
import logging
import traceback

# 🔥 DEFINIÇÃO DO CAMINHO RVC
RVC_DIR = "/app/rvc"

# Set up logging
logger = logging.getLogger(__name__)

class RVCEngine:
    def __init__(self, model_dir: str, output_dir: str):
        self.initialized = False
        self.model_dir = model_dir
        self.output_dir = output_dir
        self.vc_instances = {}

        try:
            # Check if RVC exists
            if not os.path.exists(RVC_DIR):
                logger.error(f"❌ RVC NOT FOUND AT {RVC_DIR}")
                return

            # Add to path if not already there
            if RVC_DIR not in sys.path:
                sys.path.append(RVC_DIR)

            # Import RVC only when initializing to avoid early crashes
            from infer.modules.vc.modules import VC
            from configs.config import Config

            # Use standard config path check
            # Common RVC config paths are configs/v1/ or configs/v2/
            # We look for ANY valid config to proceed
            v1_config = os.path.join(RVC_DIR, "configs", "v1", "32k.json")
            v2_config = os.path.join(RVC_DIR, "configs", "v2", "40k.json")

            if not os.path.exists(v1_config) and not os.path.exists(v2_config):
                logger.warning("⚠️ RVC Config files not found in expected paths. Initialization might fail.")

            self.config = Config()
            self.device = "cuda" if torch.cuda.is_available() else "cpu"

            self.models = {
                "soprano": {"pth": "soprano.pth", "index": "soprano.index", "transpose": 7},
                "alto": {"pth": "alto.pth", "index": "alto.index", "transpose": 3},
                "tenor": {"pth": "tenor.pth", "index": "tenor.index", "transpose": -3},
                "bass": {"pth": "bass.pth", "index": "bass.index", "transpose": -7}
            }

            self.validate_models()
            self.initialized = True
            logger.info("✅ RVC Engine initialized successfully")

        except Exception as e:
            logger.error(f"❌ Failed to initialize RVC Engine: {str(e)}")
            logger.error(traceback.format_exc())

    def validate_models(self):
        for voice, cfg in self.models.items():
            pth = os.path.join(self.model_dir, cfg["pth"])
            idx = os.path.join(self.model_dir, cfg["index"])
            if not os.path.exists(pth):
                logger.warning(f"⚠️ Model missing: {pth}")
            if not os.path.exists(idx):
                logger.warning(f"⚠️ Index missing: {idx}")

    def load_model(self, voice):
        if not self.initialized:
            raise Exception("RVC Engine not initialized")

        if voice in self.vc_instances:
            return self.vc_instances[voice]

        from infer.modules.vc.modules import VC
        cfg = self.models[voice]
        model_path = os.path.join(self.model_dir, cfg["pth"])
        index_path = os.path.join(self.model_dir, cfg["index"])

        vc = VC(self.config)
        vc.get_vc(sid=0, model_path=model_path)

        self.vc_instances[voice] = {
            "vc": vc,
            "index": index_path,
            "transpose": cfg["transpose"]
        }
        return self.vc_instances[voice]

    def run_rvc_inference(self, voice_type, input_path, output_path):
        import torch
        import librosa
        import soundfile as sf

        model = self.load_model(voice_type)
        vc = model["vc"]
        index_path = model["index"]
        transpose = model["transpose"]

        logger.info(f"RVC Processing: {voice_type}")
        audio, sr = librosa.load(input_path, sr=16000)

        # Standard RVC pipeline call
        audio_opt = vc.pipeline(
            audio,
            f0_up_key=transpose,
            file_index=index_path,
            index_rate=0.75,
            filter_radius=3,
            rms_mix_rate=0.25,
            protect=0.33
        )
        sf.write(output_path, audio_opt, 44100)

    def generate_satb(self, input_path: str, recording_id: str) -> dict:
        if not self.initialized:
            raise Exception("Cannot generate SATB: RVC Engine is not active")

        results = {}
        voices = ["soprano", "alto", "tenor", "bass"]
        for v in voices:
            filename = f"{recording_id}_{v}.wav"
            output = os.path.join(self.output_dir, filename)
            self.run_rvc_inference(v, input_path, output)
            results[v] = filename

        choir_file = f"{recording_id}_choir_mix.wav"
        choir_path = os.path.join(self.output_dir, choir_file)

        from engines.rvc_engine import mix_audio
        mix_audio(list(results.values()), choir_path, self.output_dir)
        results["choir"] = choir_file
        return results

def mix_audio(files, output_path, output_dir):
    import librosa
    import soundfile as sf
    import numpy as np

    mix = None
    sr = 44100
    for f in files:
        p = os.path.join(output_dir, f)
        if not os.path.exists(p): continue
        y, _ = librosa.load(p, sr=sr)
        if mix is None:
            mix = y
        else:
            length = min(len(mix), len(y))
            mix = mix[:length] + y[:length]

    if mix is not None:
        mix = mix / np.max(np.abs(mix)) * 0.9
        sf.write(output_path, mix, sr)
    return os.path.basename(output_path)
