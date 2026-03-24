from pydub import AudioSegment
import os

class MixEngine:
    """
    Mixes SATB vocal tracks into final choir and study outputs.
    """
    def __init__(self, input_dir: str = "tmp", output_dir: str = "tmp"):
        self.input_dir = input_dir
        self.output_dir = output_dir

    def _load_audio(self, filename: str):
        path = os.path.join(self.input_dir, filename)
        if os.path.exists(path):
            return AudioSegment.from_wav(path).normalize()
        return None

    def mix_choir(self, lead_name="lead_corrected.wav"):
        """
        Mixes lead voice with SATB harmonies.
        """
        lead = self._load_audio(lead_name)
        soprano = self._load_audio("soprano.wav")
        alto = self._load_audio("alto.wav")
        tenor = self._load_audio("tenor.wav")
        bass = self._load_audio("bass.wav")

        # Start with lead or a silent track if lead is missing
        if lead:
            # Lead is usually the reference for duration
            duration = len(lead)
            final_mix = lead
        else:
            # Fallback if lead is missing
            duration = max([len(v) for v in [soprano, alto, tenor, bass] if v] or [0])
            final_mix = AudioSegment.silent(duration=duration)

        # Mixing with specific rules
        if soprano:
            # Soprano slightly brighter (simulated with high pass and small gain)
            sop = soprano.high_pass_filter(1000).apply_gain(1.5)
            final_mix = final_mix.overlay(sop)

        if alto:
            final_mix = final_mix.overlay(alto.apply_gain(-1))

        if tenor:
            final_mix = final_mix.overlay(tenor.apply_gain(-1))

        if bass:
            # Bass slightly louder
            final_mix = final_mix.overlay(bass.apply_gain(3.0))

        # Simple Reverb Simulation (Delay + Low Pass)
        reverb = final_mix.low_pass_filter(3000).apply_gain(-20)
        final_mix = final_mix.overlay(reverb, position=30) # 30ms delay

        output_path = os.path.join(self.output_dir, "choir_mix.wav")
        final_mix.normalize().export(output_path, format="wav")

        return output_path

    def mix_study(self):
        """
        Mixes only the SATB harmonies (minus lead) for practice.
        """
        soprano = self._load_audio("soprano.wav")
        alto = self._load_audio("alto.wav")
        tenor = self._load_audio("tenor.wav")
        bass = self._load_audio("bass.wav")

        voices = [v for v in [soprano, alto, tenor, bass] if v]
        if not voices:
            return None

        duration = max([len(v) for v in voices])
        study_mix = AudioSegment.silent(duration=duration)

        if soprano: study_mix = study_mix.overlay(soprano)
        if alto: study_mix = study_mix.overlay(alto)
        if tenor: study_mix = study_mix.overlay(tenor)
        if bass: study_mix = study_mix.overlay(bass.apply_gain(2.0))

        output_path = os.path.join(self.output_dir, "study_mix.wav")
        study_mix.normalize().export(output_path, format="wav")

        return output_path

def create_mixes(input_dir: str = "tmp") -> dict:
    """
    Main entry point to generate both choir and study mixes.
    """
    engine = MixEngine(input_dir=input_dir)

    choir_path = engine.mix_choir()
    study_path = engine.mix_study()

    return {
        "choir_mix": choir_path,
        "study_mix": study_path
    }
