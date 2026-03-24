import numpy as np
import librosa
import soundfile as sf
import os
import random
from scipy.signal import butter, lfilter

def lowpass_filter(audio, cutoff, sr):
    """
    Standard low-pass filter using Scipy.
    Handles both mono and stereo signals.
    """
    nyquist = 0.5 * sr
    normal_cutoff = cutoff / nyquist
    b, a = butter(4, normal_cutoff, btype='low', analog=False)

    if len(audio.shape) > 1:
        # Stereo signal
        left = lfilter(b, a, audio[:, 0])
        right = lfilter(b, a, audio[:, 1])
        return np.vstack([left, right]).T

    return lfilter(b, a, audio)

def apply_voice_effects(y, sr, pitch_steps, formant_steps, delay_ms, pan=0.0, is_bass=False):
    """
    Applies pitch shift, formant simulation, micro-delay and stereo panning.
    """
    # 1. Micro-variation in pitch for naturalness (+/- 0.1 semitones)
    variation = random.uniform(-0.1, 0.1)
    total_pitch_shift = pitch_steps + variation

    # Apply Pitch Shift
    y_shifted = librosa.effects.pitch_shift(y, sr=sr, n_steps=total_pitch_shift)

    # 2. Formant Shift Simulation
    if formant_steps > 0:
        # Boost high frequencies for Soprano/Alto
        y_shifted = librosa.effects.preemphasis(y_shifted, coef=0.5)

    # 3. Micro Delay
    delay_samples = int(sr * (delay_ms / 1000.0))
    if delay_samples > 0:
        y_shifted = np.pad(y_shifted, (delay_samples, 0), mode='constant')

    # 4. Stereo Panning
    left_gain = np.sqrt((1.0 - pan) / 2.0)
    right_gain = np.sqrt((1.0 + pan) / 2.0)

    stereo_signal = np.vstack([y_shifted * left_gain, y_shifted * right_gain]).T

    # 5. Low-pass filter (only for Bass voice as requested)
    if is_bass:
        stereo_signal = lowpass_filter(stereo_signal, 2000, sr)

    return stereo_signal

def generate_ai_choir(input_path, output_dir, recording_id):
    """
    PRO Engine: Generates a natural SATB choir.
    """
    # Load input audio
    y, sr = librosa.load(input_path, sr=None)

    # Voice configurations
    # name: (pitch, formant, delay_ms, pan)
    configs = {
        "soprano": (7, 1, 20, -0.3),
        "alto": (3, 0.5, 35, 0.3),
        "tenor": (-3, -0.5, 45, -0.15),
        "bass": (-7, -1, 60, 0.15)
    }

    results = {}
    voice_signals = []

    for name, (p, f, d, pan) in configs.items():
        # Process voice
        is_bass = (name == "bass")
        voice_audio = apply_voice_effects(y, sr, p, f, d, pan, is_bass=is_bass)

        # Save individual voice (stereo)
        voice_filename = f"{recording_id}_ai_{name}.wav"
        voice_path = os.path.join(output_dir, voice_filename)
        sf.write(voice_path, voice_audio, sr)

        # Consistent mapping for return object
        results[name] = voice_filename
        voice_signals.append(voice_audio)

    # Generate Choir Mix
    max_len = max(sig.shape[0] for sig in voice_signals)
    mix = np.zeros((max_len, 2))

    for sig in voice_signals:
        mix[:sig.shape[0], :] += sig

    # Normalize mix
    if np.max(np.abs(mix)) > 0:
        mix = mix / np.max(np.abs(mix)) * 0.9

    choir_filename = f"{recording_id}_ai_choir_pro.wav"
    choir_path = os.path.join(output_dir, choir_filename)
    sf.write(choir_path, mix, sr)

    results["choir"] = choir_filename

    return results
