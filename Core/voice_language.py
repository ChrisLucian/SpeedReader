"""Pick a voice that can read the text's language (by writing system)."""
import re

KANA = re.compile('[぀-ヿ]')


def voice_for_text(text, voices):
    """Return the id of an installed voice for ``text``'s language, or None
    to keep the user's chosen voice."""
    if not KANA.search(text):
        return None
    return next((voice_id for voice_id, _ in voices if 'jajp' in voice_id.lower().replace('-', '')), None)
