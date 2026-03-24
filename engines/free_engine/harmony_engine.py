import os
import librosa
import soundfile as sf
import numpy as np
import uuid
import shutil

def generate_free_harmony(input_path: str, output_dir: str, recording_id: str):
    """
    Generates basic pitch-shifted harmonies (Third, Fifth, Coral).
    Matches the existing Android app expectations.
    """
    # Load audio
    y, sr = librosa.load(input_path, sr=None)

    # Generate voices
    # Third (approx 4 semitones for major third)
    third = librosa.effects.pitch_shift(y, sr=sr, n_steps=4)
    # Fifth (7 semitones)
    fifth = librosa.effects.pitch_shift(y, sr=sr, n_steps=7)
    # Coral (Mix of original + 3rd + 5th)
    coral = (y + third + fifth) / 3

    # Define paths
    third_filename = f"{recording_id}_third.wav"
    fifth_filename = f"{recording_id}_fifth.wav"
    coral_filename = f"{recording_id}_coral.wav"

    third_path = os.path.join(output_dir, third_filename)
    fifth_path = os.path.join(output_dir, fifth_filename)
    coral_path = os.path.join(output_dir, coral_filename)

    # Save files
    sf.write(third_path, third, sr)
    sf.write(fifth_path, fifth, sr)
    sf.write(coral_path, coral, sr)

    return {
        "recordingId": recording_id,
        "thirdUrl": f"/outputs/{third_filename}",
        "fifthUrl": f"/outputs/{fifth_filename}",
        "coralUrl": f"/outputs/{coral_filename}"
    }
