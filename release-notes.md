## SpeedReader v0.11.0

### Added
- **Japanese, Korean and Chinese text is read in a matching voice automatically.** When your text has kana, Hangul or Chinese characters and a voice for that language is installed, SpeedReader uses it for that reading. Other text keeps your chosen voice. To add a voice, open Windows **Settings → Time & language → Speech → Add voices** (for example 日本語), then restart SpeedReader.

### Fixed
- Long Japanese and Chinese sentences are no longer replaced with "[long text]". Those languages don't put spaces between words, so a sentence looked like one long token.

### Install
1. `winget install ChrisLucian.SpeedReader`, or download `SpeedReader-v0.11.0-win-x64.zip` and verify it against `SpeedReader-v0.11.0-win-x64.zip.sha256`.
2. Extract and run `SpeedReader\SpeedReader.exe`.
3. A brand-new certificate may still show a SmartScreen prompt on download until it builds reputation: **More info → Run anyway**.

`pystray` (LGPL-3.0) ships as plain, replaceable source in `SpeedReader\pystray\`.
