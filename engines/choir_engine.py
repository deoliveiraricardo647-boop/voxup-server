import librosa
import soundfile as sf
import numpy as np
import os

class ChoirEngine:

    def __init__(self, model_dir):
        self.model_dir = model_dir

        self.voices = {
            "soprano": 7,
            "alto": 3,
            "tenor": -3,
            "bass": -7
        }

    def pitch_shift(self, audio, sr, steps):
        return librosa.effects.pitch_shift(audio, sr=sr, n_steps=steps)

    def generate_voice(self, input_path, output_path, steps):

        audio, sr = librosa.load(input_path, sr=44100)

        shifted = self.pitch_shift(audio, sr, steps)

        sf.write(output_path, shifted, sr)

    def generate_satb(self, input_path, output_dir, recording_id):

        outputs = {}

        for voice, steps in self.voices.items():

            path = os.path.join(output_dir, f"{recording_id}_{voice}.wav")

            self.generate_voice(input_path, path, steps)

            # Store only the filename to maintain compatibility with existing response logic
            outputs[voice] = os.path.basename(path)

        return outputs
