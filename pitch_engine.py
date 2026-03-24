import logging
from typing import List, Dict
try:
    from basic_pitch.inference import predict
except ImportError:
    # This might happen if basic-pitch is not installed in the environment
    # In a real scenario, we'd ensure it's in requirements.txt
    pass

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def extract_melody(audio_path: str) -> List[Dict]:
    """
    Extracts MIDI notes from an audio file using Spotify's Basic Pitch.

    Args:
        audio_path (str): Path to the vocal audio file.

    Returns:
        List[Dict]: A list of notes with pitch, start time, and end time.
                   Example: [{"pitch": 60, "start": 0.0, "end": 0.5}]
    """
    try:
        logger.info(f"Starting melody extraction for: {audio_path}")

        # basic-pitch predict returns: model_output, midi_data, note_events
        # note_events is a list of NoteEvent(start_time_s, end_time_s, pitch_midi, amplitude, pitch_hz)
        # Note: 'predict' function handles loading the audio internally via librosa/soundfile
        _, _, note_events = predict(audio_path)

        extracted_notes = []
        for note in note_events:
            extracted_notes.append({
                "pitch": int(note.pitch_midi),
                "start": round(float(note.start_time_s), 3),
                "end": round(float(note.end_time_s), 3)
            })

        logger.info(f"Successfully extracted {len(extracted_notes)} notes.")
        return extracted_notes

    except Exception as e:
        logger.error(f"Error extracting melody from {audio_path}: {str(e)}")
        # Return empty list to prevent pipeline failure
        return []

if __name__ == "__main__":
    # Example usage / debug script
    import sys
    import json
    if len(sys.argv) > 1:
        test_audio = sys.argv[1]
        notes = extract_melody(test_audio)
        print(json.dumps(notes, indent=2))
    else:
        print("Usage: python pitch_engine.py <path_to_audio_file>")
