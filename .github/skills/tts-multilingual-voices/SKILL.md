---
name: tts-multilingual-voices
description: Use when SpeedReader must read a non-English language (Japanese, Korean, Chinese, ...), when a language "doesn't speak" or is skipped, or when changing Core/voice_language.py or the [long text] placeholder.
---

# Multilingual voices in SpeedReader

## Check what is installed first (30 s, saves a wrong diagnosis)
```pwsh
Get-ChildItem "HKLM:\SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens" | % { (Get-ItemProperty $_.PSPath).'(default)' }   # OneCore (default engine)
Get-ChildItem "HKLM:\SOFTWARE\Microsoft\Speech\Voices\Tokens"         | % { (Get-ItemProperty $_.PSPath).'(default)' }   # SAPI
```
- No voice for the language = no code fix will help. User installs one: Settings → Time & language → Speech → Add voices (日本語 → Haruka/Ayumi/Ichiro), then restarts SpeedReader.
- An English voice skips or mangles kana/kanji; a Japanese voice reads English with an accent.

## How auto-switch works
- `Core/voice_language.py` `voice_for_text(text, voices)`: first script hit in `SCRIPT_LOCALES` wins (kana→`jajp` BEFORE Han→`zhcn`, because Japanese uses kanji too). Hangul→`kokr`.
- REPEAT: matching is on the voice **id**, lowercased with `-` removed: OneCore ids hold `MSTTS_V110_jaJP_HarukaM`; SAPI ids hold `TTS_MS_JA-JP_HARUKA_11.0`. OneCore **display names carry NO language** ("Microsoft Haruka"), so never match on the name.
- Returns `None` → engines fall back to the user's chosen voice (`voice or self._voice`).
- Wired only in `MainFrame.speak_on_thread` (GUI). MCP agents keep their claimed voice (YAGNI).
- Whole utterance, one voice. Per-sentence switching would need several utterances and highlight-offset bookkeeping; not built.

## HIGH-RISK/REPEAT: spaceless scripts vs `[long text]`
- `Core/text_processing.py` collapses 40+ char runs without whitespace into `[long text]` (hashes, paths). Japanese/Chinese have no spaces, so that rule deleted whole sentences until it excluded `SPACELESS_SCRIPTS_JA_ZH_KO`. Keep the exclusion; `test_preprocess_keeps_long_japanese_sentence` guards it.

## Add a language with a new script
1. Test in `tests/test_voice_language.py` with a real-shaped OneCore id.
2. Add `(re.compile('[range]'), 'xxyy')` to `SCRIPT_LOCALES` (order matters for shared scripts).
3. If the script has no spaces, add its range to `SPACELESS_SCRIPTS_JA_ZH_KO` (rename if needed).
4. README Controls bullet.
- Latin-script languages (French, Spanish...) can't be told apart by script; that needs a language detector (not built).
