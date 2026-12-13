# SpeedReader — Agent Instructions

Desktop GUI app that uses text-to-speech to read pasted text aloud at high WPM, while highlighting the current word. Python + tkinter, packaged to a Windows EXE. See [README.md](README.md) for background and usage tips.

## Architecture

Thin MVC split — keep new UI logic in the frame, not in entry points:

- [SpeedReader.py](SpeedReader.py) — entry point. Instantiates the controller and runs `mainloop()`. Keep it minimal.
- [Controllers/SpeedReaderController.py](Controllers/SpeedReaderController.py) — subclass of `tkinter.Tk`. Owns the window (title, grid weights, DPI, icon, sv-ttk theme, title bar) and mounts `MainFrame`.
- [Frames/MainFrame.py](Frames/MainFrame.py) — subclass of `ttk.Frame`. Main window: widget layout (manual `grid` with `row_index` counter), TTS engine wiring, theme toggle, placeholder, and key bindings. Keep under 500 lines.
- [Frames/dialogs.py](Frames/dialogs.py) (Agent Voices, Server), [Frames/chrome.py](Frames/chrome.py) (DPI, dark title bar, icon), [Frames/media_control.py](Frames/media_control.py) (`MediaControlMixin`: pause/resume system media), [Frames/ui_pump.py](Frames/ui_pump.py) (`UiPumpMixin`: drains the cross-thread callback queue every 15 ms), [Frames/reading_controls.py](Frames/reading_controls.py) (`ReadingControlsMixin`: Pause/Resume, double-click read-from-word via `speak_from(offset)`, ←/→ sentence skip), [Frames/file_open.py](Frames/file_open.py) (`FileOpenMixin`: Ctrl+O / `open_file`), [Frames/focus_mode.py](Frames/focus_mode.py) (`FocusModeMixin`: F11), [Frames/shortcuts_help.py](Frames/shortcuts_help.py) (`ShortcutsHelpMixin`: F1 / Shortcuts… page), [Frames/session_memory.py](Frames/session_memory.py) (`SessionMemoryMixin`: resume where you left off, via [Core/session.py](Core/session.py)), [Frames/speed_training.py](Frames/speed_training.py) (`SpeedTrainingMixin`: +25 WPM per finished reading, [Core/speed_training.py](Core/speed_training.py)), [Frames/agent_speech.py](Frames/agent_speech.py) (`AgentSpeechMixin`: MCP `speak_external`), [Frames/tray.py](Frames/tray.py) (pystray tray icon, injectable).
- HIGH-RISK/REPEAT: every new key binding or hidden option MUST be added to [Core/shortcuts.py](Core/shortcuts.py) `SHORTCUTS` (with its Tk sequence) in the same change — `test_every_in_window_shortcut_is_bound` checks listed bindings exist, and the F1 page reads this table.
- HIGH-RISK/REPEAT: MainFrame is ~490 lines — new UI behaviour goes in a new mixin, never MainFrame.
- HIGH-RISK/REPEAT: per-user state that changes while reading (the resume session) lives in `%LOCALAPPDATA%\SpeedReader\` ([Core/session.py](Core/session.py)), NEVER beside the EXE: that folder can be read-only and its `config.json` ships in the zip. Tests redirect it via `SPEEDREADER_SESSION` (set in `testsupport/locks.py`). Only int (user) utterance names are saved/trained on; agent speech (name `None`) never is.
- Startup update check: [Core/update_check.py](Core/update_check.py) (GitHub latest-release API on a daemon thread; never raises) against [Core/version.py](Core/version.py). REPEAT: bump `__version__` with every release tag.
- [SpeedReader.py](SpeedReader.py) `main()` takes the single-instance guard first ([Core/single_instance.py](Core/single_instance.py): named mutex + auto-reset "Show" event via kernel32). HIGH-RISK/REPEAT: a second launch only signals the first (which posts `show_window` through `callbacks`) and exits, before any Tk/tray/hotkey/MCP port exists; never build the controller before `acquire()`. Then it passes `sys.argv` to `open_from_args` so a file dropped onto the EXE opens.
- Controller also starts the system-wide `Ctrl+Alt+B` hotkey ([Core/global_hotkey.py](Core/global_hotkey.py), Win32 `RegisterHotKey` on its own thread) and the tray; closing the window hides to tray, tray **Quit** exits.
- HIGH-RISK/REPEAT: tkinter is NOT thread-safe. Anything arriving from another thread (SAPI callbacks, MCP `speak_external`, hotkey, tray) must `self.callbacks.post(...)` ([Core/ui_dispatch.py](Core/ui_dispatch.py) `CallbackQueue`, collapses identical back-to-back calls) — never touch widgets or call `after()` off the UI thread. Touching widgets from the SAPI thread crashed the EXE natively on long tokens.
- [tools/release.py](tools/release.py) — unit-tested release packaging (`python -m tools.release v0.6 [--publish]`): refuses unsigned builds, zips without logs, writes `.sha256` + winget manifests, `gh release create`.
- [testsupport/locks.py](testsupport/locks.py) — pytest plugin (registered in root `conftest.py`). HIGH-RISK/REPEAT: every real OS side effect is stubbed (`STUBS`) or raises `SideEffectLocked` (`LOCKED`) in tests; add any new OS-touching API (hotkeys, tray, clipboard, registry, network, files outside tmp) to these tables in the same change.
- Theme: [sv-ttk](https://github.com/rdbende/Sun-Valley-ttk-theme) styles ttk widgets; plain tk widgets (`Text`, placeholder, link) are coloured from [Core/theme.py](Core/theme.py) `palette()`/`text_style()`. HIGH-RISK/REPEAT: always pass the root explicitly (`sv_ttk.set_theme(theme, root)`, `StringVar(master=...)`) — tkinter's global default root can be a stale `Tk` (flaky tests, "Theme ... already exists"). Set the theme and flush `<<ThemeChanged>>` (`update()`) BEFORE building widgets, or sv-ttk's `tk_setPalette` overwrites tk widget colours.
- [Core/](Core/) — GUI-free, unit-tested logic shared by the GUI and the MCP server: text preprocessing/word-window ([Core/text_processing.py](Core/text_processing.py), which strips Markdown marks first via [Core/markdown_text.py](Core/markdown_text.py) when `looks_like_markdown`; Markdown is line-based, so it runs BEFORE newlines are flattened), auto voice-by-script ([Core/voice_language.py](Core/voice_language.py) `voice_for_text`: kana→ja-JP, Hangul→ko-KR, Han→zh-CN, matched in the voice id; `None` keeps the user's voice; GUI `speak_on_thread` only, see `tts-multilingual-voices` skill — HIGH-RISK/REPEAT: the `[long text]` placeholder must keep excluding `SPACELESS_SCRIPTS_JA_ZH_KO`, or whole Japanese/Chinese sentences vanish), the GUI callback engine ([Core/speech_engine.py](Core/speech_engine.py)), the headless blocking speak ([Core/speech.py](Core/speech.py)), the shared-rate TTS entry point ([Core/speak_service.py](Core/speak_service.py)), microphone/"in a call" detection ([Core/call_detection.py](Core/call_detection.py)), and opt-in MCP hosting config ([Core/config.py](Core/config.py)). No tkinter/pyttsx3 imports leak into tests — `pyttsx3` is injected for mocking.
- [mcp_server.py](mcp_server.py) — locally hosted MCP server exposing `speak` (plus voice claim/release, `stop_speaking`, `speech_status`) so agents can read text aloud on the host. Runs over **stdio only**: the agent spawns `python mcp_server.py` (`build_stdio`: config voices, the GUI's saved `ui.wpm` re-read per speak). HIGH-RISK/REPEAT: the GUI does NOT host MCP (HTTP hosting was removed: ECONNREFUSED whenever the app was closed), never re-add it; stdout is the JSON-RPC channel, so no `print()` on the server path. Registered in [.mcp.json](.mcp.json) (Claude Code) and `.vscode/mcp.json`. See the `speedreader-mcp-server` skill.


## TTS engine model (the core pattern)

- Two engines share one interface (`speak/stop/flush/prime_async/get_voices/set_voice`, pyttsx3-style kwargs callbacks): [Core/onecore_engine.py](Core/onecore_engine.py) `OneCoreEngine` (**default**, WinRT `Windows.Media.SpeechSynthesis`, up to ~840 WPM) and [Core/speech_engine.py](Core/speech_engine.py) `SpeechEngine` (SAPI via pyttsx3). [Core/engine_factory.py](Core/engine_factory.py) picks by `config.json` `speech.engine` and falls back to SAPI if WinRT fails.
- HIGH-RISK/REPEAT: SAPI clamps at ~470 WPM (`Rate` -10..10) — raising the WPM never makes SAPI faster. Speed beyond that = OneCore (see `tts-speed-ceiling` skill).
- HIGH-RISK/REPEAT: OneCore ([Core/onecore_backend.py](Core/onecore_backend.py)) runs ALL WinRT calls on one dedicated executor thread (MTA) — WinRT `.get()` raises "Cannot call blocking method from single-threaded apartment" on the tkinter/pytest main thread. Playback is winmm `PlaySoundW(SND_ASYNC|SND_MEMORY)` via ctypes (keep the buffer alive); `winsound` sync play can't be stopped cross-thread. Word callbacks are timed from cue timestamps on the speak thread.
- Speech runs on a **daemon `threading.Thread`** (`speak_on_thread`) so the tkinter UI stays responsive. UI updates are driven by `pyttsx3` callbacks, not by polling.
- HIGH-RISK/REPEAT: pyttsx3's SAPI5 engine is a **COM object** — it MUST be created, pumped (`startLoop`), and have its callbacks delivered on the **SAME thread**. Creating it on the tkinter main thread but pumping it on another thread makes word/utterance callbacks fire with no Python thread state and crashes the process (`PyEval_RestoreThread ... thread state NULL`, strict on Python 3.12+/3.14). So `MainFrame.__init__` calls `self.speech.prime_async(500)`, which creates AND pumps the engine (and enumerates voices) on **one dedicated daemon thread**, before `get_voices()`. Never call `pyttsx3.init()` / create the engine on the main thread.
- The engine is initialized **once** and reused on that loop thread. `startLoop()` is called exactly once (guarded by `_started`). The main thread and MCP server thread never touch the COM engine: `get_voices()` returns the loop-thread-enumerated voices (cached/waited-for), `speak()` waits for the engine (`_await_engine`) then only `setProperty('rate', ...)` + `say(...)`, and `set_voice()` is store-only (applied per-utterance). Do not re-init or call `startLoop()` again.
- Callbacks map to UI state:
  - `started-utterance` → `onStart` (toggle Speak/Stop button states)
  - `started-word` → `onStartWord` (move the red `current word` tag, update the spoken/current/next labels, advance the progress bar)
  - `finished-utterance` → `onEnd`
- Word highlighting uses tkinter Text indices of the form `"1.{char_offset}"` — text is treated as a single line, so input newlines are replaced with spaces in `speak()` before speaking.

## Conventions

- `pyttsx3` is **pinned to `2.71`** in [requirements.txt](requirements.txt) due to a known bug — do not bump it without checking https://github.com/nateshmbhat/pyttsx3/issues/78.
- Tag name constant `TAG_CURRENT_WORD` is defined at the **bottom** of `MainFrame.py`; it must stay defined before use at runtime (module-level, evaluated at call time).
- Button enable/disable is checked via `widget['state'].__str__() == NORMAL/DISABLED`; follow that pattern for new buttons.
- Targets/tested on **Python 3.14, Windows** (uses the Windows SAPI voice via pyttsx3); originally developed on 3.7.

## Run & build

```pwsh
pip install -r requirements.txt
python SpeedReader.py
```

The agent spawns the MCP server over stdio (venv python + `mcp_server.py`, wired in [.mcp.json](.mcp.json)); it runs with or without the GUI and speaks at the `ui.wpm` the GUI last saved. HIGH-RISK/REPEAT: stdio only. The built EXE can't serve it (stdout is forced to a file), and nothing may print to stdout on the server path.

Build a standalone EXE with Nuitka (output `SpeedReader.dist\SpeedReader.exe`, `config.json` copied beside it):

```pwsh
.\build.ps1
```

HIGH-RISK/REPEAT: Smart App Control only trusts CA-chained signatures — never self-signed. `build.ps1` signs via Azure Artifact Signing when `ARTIFACT_SIGNING_ENDPOINT/ACCOUNT/PROFILE` are set (see README, `windows-code-signing` skill). Any binary added to the dist must be signed too.

HIGH-RISK/REPEAT: pystray is LGPL-3.0 — `build.ps1` excludes it (and `six`) from compilation (`--nofollow-import-to` + `--no-deployment-flag=excluded-module-usage`) and copies the source beside the EXE. Without the deployment flag the EXE dies at start ("actively excluded"); always smoke-run the built EXE after build changes.

HIGH-RISK/REPEAT: the Zig backend links for the BUILD machine's CPU unless `LDFLAGS=-march=x86_64` (set in `build.ps1`). The build PC has AVX-512, and without that flag the EXE crashed with 0xc000001d on CPUs without AVX-512. `build.ps1` fails if the AVX-512 memcpy bytes `62F17C48` appear in the EXE.

HIGH-RISK/REPEAT: Nuitka must run from the venv (`python -m nuitka` after activation), never the global `nuitka` — it bundles whatever site-packages its interpreter sees. See the `nuitka-build-debug` skill.

GUI-free logic lives in [Core/](Core/) so it can be unit tested (and is reused by the MCP server) without tkinter or audio. Run the tests with:

```pwsh
pip install -r requirements-dev.txt
python -m pytest -q
```

The tests mock `pyttsx3` (see [tests/test_speech_engine.py](tests/test_speech_engine.py)) — they cover our logic, not the external engine. The GUI still has no automated coverage; verify UI changes by running the app and exercising Speak/Stop and the `Ctrl+B` (paste & speak) / `Ctrl+A` (select all) shortcuts.

# Custom Instructions
- ALWAYS dogfood your own MCP server. Whenever you need to ask me a question or finish a task, use the MCP to read it out loud. If the MCP is not available, remind me to turn it on for dogfooding purposes.
- ALWAYS add or update unit tests whenever functionality is added or changed — in the same change, never defer it. Put GUI-free logic in [Core/](Core/) so it can be tested, and run `python -m pytest -q` to confirm green before finishing.
- be repetitive in instructions and skills with high risk items due to the unpredictability of large language models
- list skills you used in completing the prompt
- ALWAYS create (not just suggest) any skill you wished you had before starting the prompt — create the missing `SKILL.md` under `.github/skills/<name>/` before finishing, then list what you created
- always end out chats with a 🏃‍♂️‍➡️ emoji
- favor brevity and yagni
- ALWAYS keep [README.md](README.md) up to date for GitHub users when behavior, setup, run/build steps, or user-facing features change (e.g. the MCP server, config, shortcuts) — update it in the same change, never defer it
- be repetitive in instructions and skills with high risk items due to the unpredictability of large language models
- REPEAT: missing skills must be CREATED as files, never left as suggestions
- REPEAT: user-facing changes are not done until [README.md](README.md) reflects them
- REPEAT: added or changed functionality is not done until unit tests cover it and `pytest` is green

# Agent Instructions
Always reply to me in information dense bullets.
Favor YAGNI.
Favor LEAN and Elimination of LEAN deadly wastes.
Always create the below checklist for every prompt:

## Checklist Manifesto
Always use your checklist or todo list tool to track items. Do not leave it to chance that you will remember later.
Immediately before implementing any prompts set up the following tasks as a checklist.
- Prod Check
- Preparatory Unit Test Coverage
- Make it easy to change (which may be hard) (refactoring)
- Make the easy change
- Security Review
- Scout Rule
- Single Loop Learning
- Double Loop Learning
- Canary

## Prod Check
When applicable, evaluate the existing health of the production system.

## Preparatory Unit Test Coverage
Ensure the area that will be changed has approrpriate characterization tests making it safe to refactor.
Ensure characterization tests pass before starting any refactoring. 

## Make it easy to change (which may be hard)
Refactor to common computer science grounded design patterns.
The resulting code should be easy to read, limited in file length, appropriately decoupled, and cohesive.

## Make the easy change
Complete the prompt considering YAGNI and DRY concepts in software development. 

## Security Review
Evaluate for common OWASP pitfalls.
Run automated audits like pip audit, npm audit and correct package issues.
Evaluate for harder to detect problems with the system such as IDOR vulnerabilities.

## Scout Rule
Always leave the code better than you found it. Perform one of the following in priority order each time a prompt leads you to this area of the code.
- Evaluate Code Coverage and add more complete tests
- File length gate, reduce the file length of the files when over 500 lines by refactoring
- Mutation testing, use a analysis tool to perform mutant hunting on the modified files. For example Cosmic Ray in Python or Striker in Angular.

## Single Loop Learning
Learn from the tasks you complete:
Always end all of our chats with a list of skills that you used.
Always create new skills in your skills folder that you wish you had before starting the prompt. Actually write the file now.

## Double Loop Learning
Learn from the process improvement opportunities:
## Double Loop Learning
Learn from the process improvement opportunities:
Always evaluate the process used here using a lens of Lean Software Development, Agile, Systems Thinking, Safety, Security, and Continuous Improvement.

**Build/Distribution Best Practices:**
- When using static compilers (like Nuitka) with libraries that have complex internal dependencies (e.g., COM objects, deeply nested components like `pyttsx3`), always verify the build spec file (`.spec`) is updated to manually include all required dependency modules using compiler flags (e.g., `--include-module=missing_module`).
- **Resource Dependency Validation:** For UI frameworks (Tkinter/Tcl/Tk) or system-level interactions (COM/DLLs), the build process must be validated against the *live* target machine's environment. When a resource error occurs (like Tcl/Tk missing init.tcl), the machine's OS environment and the full dependency chain must be inspected manually, and the build process adapted (e.g., by copying required DLLs directly, bypassing compiler inclusion flags).

## Canary
Always end all of our chats with "# 🪁" Emoji. It should render as a markdown header so the Emoji will be large.
