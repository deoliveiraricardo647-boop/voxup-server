import music21
from typing import List, Dict

def generate_satb(melody_notes: List[Dict]) -> Dict[str, List[Dict]]:
    """
    Generates SATB harmony from a given melody.

    Args:
        melody_notes: List of dicts with 'pitch' (MIDI), 'start' (s), 'end' (s).

    Returns:
        Dict with keys 'soprano', 'alto', 'tenor', 'bass', each containing note dicts.
    """
    if not melody_notes:
        return {"soprano": [], "alto": [], "tenor": [], "bass": []}

    # 1. Create a music21 Stream to analyze the key
    s = music21.stream.Stream()
    for n in melody_notes:
        m21_note = music21.note.Note(midi=n['pitch'])
        m21_note.quarterLength = (n['end'] - n['start']) * 2 # simple mapping
        s.append(m21_note)

    # Analyze key
    detected_key = s.analyze('key')

    # Define primary chords in the detected key (I, IV, V)
    chords_in_key = {
        'I': music21.roman.RomanNumeral('I', detected_key),
        'IV': music21.roman.RomanNumeral('IV', detected_key),
        'V': music21.roman.RomanNumeral('V', detected_key)
    }

    soprano = []
    alto = []
    tenor = []
    bass = []

    for n in melody_notes:
        pitch = n['pitch']
        start = n['start']
        end = n['end']
        m21_note = music21.note.Note(midi=pitch)

        # 2. Estimate chord based on the melody note
        # Simple logic: which primary chord contains this note?
        chosen_chord = chords_in_key['I'] # Default
        for label in ['I', 'V', 'IV']:
            if m21_note.pitch.pitchClass in [p.pitchClass for p in chords_in_key[label].pitches]:
                chosen_chord = chords_in_key[label]
                break

        root = chosen_chord.root().pitchClass
        third = chosen_chord.third.pitchClass
        fifth = chosen_chord.fifth.pitchClass

        # 3. Generate Voices with standard ranges
        # Soprano follows melody
        soprano.append({"pitch": pitch, "start": start, "end": end})

        # Alto: nearest third below melody (roughly G3-D5)
        a_pitch = _get_nearest_pitch(third, pitch - 4, 55, 74)
        alto.append({"pitch": a_pitch, "start": start, "end": end})

        # Tenor: nearest fifth below alto (roughly C3-G4)
        t_pitch = _get_nearest_pitch(fifth, a_pitch - 5, 48, 67)
        tenor.append({"pitch": t_pitch, "start": start, "end": end})

        # Bass: root note in bass range (roughly E2-C4)
        b_pitch = _get_nearest_pitch(root, 48, 40, 60)
        bass.append({"pitch": b_pitch, "start": start, "end": end})

    return {
        "soprano": soprano,
        "alto": alto,
        "tenor": tenor,
        "bass": bass
    }

def _get_nearest_pitch(pitch_class: int, target_midi: int, min_midi: int, max_midi: int) -> int:
    """Finds the best MIDI pitch for a given pitch class within a range."""
    # Start with a base MIDI note for the pitch class
    midi = pitch_class + (12 * (target_midi // 12))

    # Adjust octaves to get closest to target
    if abs((midi + 12) - target_midi) < abs(midi - target_midi):
        midi += 12
    elif abs((midi - 12) - target_midi) < abs(midi - target_midi):
        midi -= 12

    # Clamp to range
    while midi < min_midi:
        midi += 12
    while midi > max_midi:
        midi -= 12

    return int(midi)

if __name__ == "__main__":
    # Test
    test_melody = [
        {"pitch": 60, "start": 0.0, "end": 1.0},
        {"pitch": 64, "start": 1.0, "end": 2.0},
        {"pitch": 67, "start": 2.0, "end": 3.0},
    ]
    result = generate_satb(test_melody)
    import json
    print(json.dumps(result, indent=2))
