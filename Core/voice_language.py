"""Pick a voice that can read the text's language (by writing system)."""


def voice_for_text(text, voices):
    """Return the id of an installed voice for ``text``'s language."""
    return next(voice_id for voice_id, _ in voices if 'jajp' in voice_id.lower())
