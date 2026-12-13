"""Pick a voice that can read the text's language (by writing system)."""
import re

SCRIPT_LOCALES = [
    (re.compile('[぀-ヿ]'), 'jajp'),
    (re.compile('[가-힯]'), 'kokr'),
    (re.compile('[一-鿿]'), 'zhcn'),
]


def voice_for_text(text, voices):
    """Return the id of an installed voice for ``text``'s language, or None
    to keep the user's chosen voice."""
    locale = next((loc for script, loc in SCRIPT_LOCALES if script.search(text)), None)
    if locale is None:
        return None
    return next((voice_id for voice_id, _ in voices if locale in voice_id.lower().replace('-', '')), None)
