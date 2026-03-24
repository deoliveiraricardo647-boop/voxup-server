import os
from pydub import AudioSegment
from typing import List, Dict

class SampleEngine:
    """
    Renders SATB harmony data into audio tracks using vocal samples.
    """
    def __init__(self, samples_root: str = "samples"):
        self.samples_root = samples_root
        self.voices = ["soprano", "alto", "tenor", "bass"]
        self.sample_cache = {}

    def _get_nearest_sample(self, voice: str, target_pitch: int) -> str:
        """
        Finds the closest .wav file in the voice's folder.
        Assumes filenames are MIDI numbers (e.g. '60.wav').
        """
        voice_folder = os.path.join(self.samples_root, voice)
        if not os.path.exists(voice_folder):
            return None

        try:
            samples = [f for f in os.listdir(voice_folder) if f.endswith(".wav")]
        except FileNotFoundError:
            return None

        if not samples:
            return None

        available_pitches = []
        for s in samples:
            try:
                pitch = int(os.path.splitext(s)[0])
                available_pitches.append(pitch)
            except ValueError:
                continue

        if not available_pitches:
            return None

        # Find the sample with the closest pitch to the target
        closest = min(available_pitches, key=lambda p: abs(p - target_pitch))
        return os.path.join(voice_folder, f"{closest}.wav")

    def _apply_pitch_shift(self, audio: AudioSegment, semitones: float) -> AudioSegment:
        """
        Shifts pitch by changing the sample rate.
        Note: This also affects playback speed/duration.
        """
        if semitones == 0:
            return audio
        new_sample_rate = int(audio.frame_rate * (2.0 ** (semitones / 12.0)))
        return audio._spawn(audio.raw_data, overrides={'frame_rate': new_sample_rate}).set_frame_rate(audio.frame_rate)

    def render_voice(self, voice_name: str, notes: List[Dict], output_path: str) -> str:
        """
        Creates a single vocal track for a specific voice (e.g., Soprano).
        """
        if not notes:
            return None

        # Determine total duration based on the last note's end time
        max_end = max(n['end'] for n in notes)
        # Create silent track with extra padding
        track = AudioSegment.silent(duration=int(max_end * 1000) + 1000)

        for note in notes:
            pitch = note['pitch']
            start_ms = int(note['start'] * 1000)
            duration_ms = int((note['end'] - note['start']) * 1000)

            if duration_ms <= 0:
                continue

            sample_path = self._get_nearest_sample(voice_name, pitch)
            if not sample_path:
                continue

            if sample_path not in self.sample_cache:
                try:
                    self.sample_cache[sample_path] = AudioSegment.from_wav(sample_path)
                except Exception:
                    continue

            sample = self.sample_cache[sample_path]

            # Calculate how many semitones to shift the sample
            sample_pitch = int(os.path.splitext(os.path.basename(sample_path))[0])
            shift = pitch - sample_pitch

            # Apply shift and match duration
            note_audio = self._apply_pitch_shift(sample, shift)

            if len(note_audio) > duration_ms:
                note_audio = note_audio[:duration_ms]
            else:
                # Loop the sample if it is shorter than the required duration
                loops = (duration_ms // len(note_audio)) + 1
                note_audio = (note_audio * loops)[:duration_ms]

            # Apply small fades to avoid audio artifacts between notes
            note_audio = note_audio.fade_in(50).fade_out(50)

            # Overlay the note onto the main voice track
            track = track.overlay(note_audio, position=start_ms)

        track.export(output_path, format="wav")
        return output_path

def render_voices(harmony_data: Dict[str, List[Dict]], output_dir: str = "tmp") -> Dict[str, str]:
    """
    Main entry point to render all harmony voices into separate files.
    """
    engine = SampleEngine()
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    results = {}
    for voice in ["soprano", "alto", "tenor", "bass"]:
        if voice in harmony_data and harmony_data[voice]:
            out_file = os.path.join(output_dir, f"{voice}.wav")
            path = engine.render_voice(voice, harmony_data[voice], out_file)
            if path:
                results[voice] = path
    return results
