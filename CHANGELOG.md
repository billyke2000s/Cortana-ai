# Changelog

All notable changes. Dates are UK time.

## [1.8.3] - 2026-12-14

- Live progress with the OpenJarvis brain: while OpenJarvis works, Cortana shows each step ("Opening an app", "Clicking", "Running a command", "Searching the web"…) and says "On it, Chief." once, instead of staying silent until the whole task is done.
- Systems → Brain shows an OpenJarvis checklist (installed and version, server part, uv, settings, full Windows control, running) and an **Update OpenJarvis** button that downloads and installs the latest OpenJarvis with its server part, installing uv first if needed. Your own edits in the OpenJarvis folder are never overwritten.
- Windows control works straight after uv is installed: Cortana gives OpenJarvis uv's folder when she starts it.
- Cortana's OpenJarvis settings now offer only tools that work on a normal Windows install (web search, web requests, code, files, PDFs, calculator, thinking, memory). The browser tools (need Playwright), Apple Calendar (Mac only), weather (Cortana does that herself) and notes search (nothing indexed) are gone. The tool descriptions OpenJarvis sends the model on every step shrink from about 9,000 to 3,900 characters. Settings written by an earlier Cortana are upgraded (backup kept); a list you edited yourself is left alone.

## [1.8.2] - 2026-12-14

- With the OpenJarvis brain and Full access both on, OpenJarvis now gets full PC control through Windows-MCP: commands (PowerShell), files, registry, processes, mouse and keyboard, with no approval card (owner request). It is set up automatically when both switches are on; an older restricted setup is upgraded. Phone requests still never reach OpenJarvis.
- Correct the 1.8.0 note: with the OpenJarvis brain, Cortana's own approved command and mouse tools are not used.
- Tests no longer write to the real `~/.openjarvis` folder.

## [1.8.1] - 2026-12-14

- Restore the opt-in OpenJarvis brain from 1.8.0 on top of 1.7.5 (Systems → Brain → OpenJarvis). Cortana stays the face and voice; your local OpenJarvis server does the thinking with its tools. Its approval requests appear as Cortana approval cards, and Windows control through Windows-MCP is available again.
- Cortana's starter OpenJarvis settings now replace OpenJarvis's own "identify yourself as OpenJarvis" prompt, so she answers as Cortana.

## [1.7.5] - 2026-12-04

- Start the model, microphone, voice and phone connection independently. Show setup failures against the affected component and record details in the local startup log.
- Add a widescreen display mode for the hologram, transcript and microphone. Keep the settings panel clear of bottom navigation in shorter desktop windows.
- Clarify Windows setup, network use and the scope of release checks in the documentation.

## [1.7.4] - 2026-11-26

- Add a two-column layout for wide desktop windows and retain the compact mobile layout.

## [1.7.3] - 2026-11-26

- Restore the original animated holographic interface in an embedded WebView2 desktop window. Remove the replacement Tk chat from the launch path, retaining the independent control indicator and Escape stop.
- Verify that the packaged desktop host loads the original UI before publishing.

## [1.7.2] - 2026-11-26

### Desktop and control
- Native Tk desktop interface is the default, with chat history, microphone, speech, model selection, settings, approvals and phone pairing. The existing web UI remains optional.
- Press Escape anywhere on the active Windows desktop to cancel computer control; mouse movement alone no longer stops it. Stop on the approval card remains available.
- Latch Escape during model inference and check cancellation during input sequences. Added regression coverage.

### Previous changes (2026-11-03)

### Fixed
- Apply pairing and the static-file whitelist to HEAD requests, which previously inherited unrestricted file-metadata handling. API HEAD requests return 405 without a body.
- Reject non-boolean settings before saving any changes; strings such as `"false"` no longer enable PC controls, abilities or PC file access.
- Reject missing, blank and non-text folder paths before scanning; a blank path no longer indexes the current working folder.
- Refresh stale wake-word and phone-access documentation for the restored 1.7.1 runtime.

### Changed
- Restore the 1.7.1 application, build configuration and tests at the owner's request. Remove the 1.8 OpenJarvis bridge, Brain controls and API routes; Cortana uses its built-in Ollama runtime again. Existing release tags and Git history remain intact.
- Use the existing v1.7.1 release for the matching Windows executable. This rollback does not replace an installed executable or modify user data or OpenJarvis settings.

## [1.8.0] - 2026-11-01

### Added
- **OpenJarvis brain** (Systems → Brain → Who thinks: OpenJarvis). Cortana stays the face, voice and hologram; conversations on the PC go to your local OpenJarvis server, whose agent uses its tools (web, browser, code, files, PDFs, memory, knowledge, weather, calendar) and MCP servers. Cortana starts OpenJarvis from your OpenJarvis folder when it isn't running, and answers herself if it can't start. Timers, reminders and weather stay with Cortana. From the phone she always answers herself.
- First switch to OpenJarvis writes a Cortana-ready OpenJarvis settings file if there is none: orchestrator agent, Cortana's own Ollama and model (one copy in graphics memory), local-only server. Existing settings are never replaced.
- **Give OpenJarvis control of Windows**: adds Windows-MCP (clicks and types using Windows' own list of buttons and fields, not pixel guessing) with PowerShell, Registry, FileSystem and Process switched off; commands stay with Cortana's approved run_command. Needs Full access on; the original OpenJarvis settings are kept as `config.toml.cortana-backup`.
- OpenJarvis's approval requests appear as Cortana approval cards on the PC.

## [1.7.1] - 2026-11-01

### Added
- You can see when she has control: a glowing blue frame round the whole screen ("CORTANA HAS CONTROL · move your mouse to take over") and a Cortana-blue cursor. The frame is click-through and hidden from screenshots; your own cursor comes back when she finishes, fails or is stopped (and on the next start if the app crashed mid-task).
- Faster mouse/keyboard steps: the screen is captured inside the app instead of starting PowerShell for every step, and the pause between steps is shorter.

### Changed
- To stop her, just move your mouse (or press Stop). The top-left-corner stop is gone: her own clicks could land there.

### Fixed
- She knows about full access: when it's on she says so and uses it; when it's off she tells you to switch it on in Systems; on the phone she explains it only works on the PC. (In 1.7.0 she answered "do you have full system control?" from the old ability list and said no.)
- With full access on, an instruction to act on the PC ("open Notepad and type hello", "play…", "install…") that she only talks about now sends her back once to actually do it, which shows the approval card. Seen on the owner's PC: "I'll open Notepad and type hello right now", and nothing happened.

## [1.7.0] - 2026-11-01

### Added
- **Full access mode** (Systems → Full access, off by default, PC only): she can run PowerShell commands and use the mouse and keyboard to do things in any app ("play something chill on Spotify"). Every command, and every mouse/keyboard task, is shown for approval first; move the mouse yourself or press Stop to end a task; everything is logged in `full-access.log`.
- Hologram projection look (Systems dialog → Hologram effect: Full / Subtle / Off): glowing edges with a see-through core, fine scan lines drifting up, an interference band sweeping up, thin light streaks over her surface, a slight flicker and an occasional split-second glitch (a slice jumps sideways with a colour split). Original procedural effect; reduced-motion keeps the look but stops the movement.
- Crash log: errors in any part of the app and native crashes are written to `crash.log` in the Cortana data folder.

### Fixed
- Old copies of the app left in the Temp folder after "Failed to remove temporary directory" are cleaned up on the next start.
- "Hey Cortana" works again. Since 1.5 a small keyword detector screened every burst first and threw away clear "Hey Cortana"s before Whisper heard them; Whisper decides again, as in 1.4. Interrupting her while she speaks also uses Whisper now.

## [1.6.0] - 2026-11-01

### Added (step 2: brain)
- Deep thinking: 🧠 toggle in Chat, or ask her to "think carefully" / "take your time". Reasoning is never spoken.
- Auto memory size: up to 16,384 tokens when the model and its cache fit on the graphics card (Systems → Brain; Standard keeps 6,144).

### Added (step 3: proactive)
- She tells you when new documents appear in your Documents folders (and reads them in), when a download finishes (opt-in), and reads a daily briefing at a time you choose. Windows pop-ups for each, titled "Cortana".

### Added (steps 4-6: ask before doing, work abilities)
- Ask before doing: anything that changes your PC shows an approval card in Chat (Approve/Cancel, or say "yes"/"cancel").
- Make files (Word, CSV, text, Markdown, web page) in Documents\\Cortana; exact table totals and arithmetic; tidy Downloads/Desktop/Documents by type (moves only, duplicates listed); PC health check; email drafts in your mail app.
- Pictures in Chat (📎, up to 2 per question, not saved). Deep thinking allows up to 6 steps.
- Work tools are only offered when the question is about them, so ordinary answers keep the same context budget.

### Fixed
- Long documents are split at line ends where possible, so table rows stay whole.
- Timers and reminders can't be faked: a plain "set a 10 minute timer…" or "remind me to … at 6pm" is set by the app first, then she confirms it; for any other action she claims without doing (remember, add to list…), the app sends the model back once to actually do it. The 9B model was caught twice in release checks saying it had done things it hadn't.
- CSV files made on Windows no longer get doubled line breaks (blank rows in Excel); caught by the Windows CI run.
- Browser check waits on requests instead of a 0.7-second "Saved." message (it was flaky).

### Step 1: speed and fixes

### Fixed
- Cortana's voice no longer re-hashes and re-unpacks its 109 MB model archive (and the 87 MB lip-sync zip) on every launch; it unpacks once (`.unpacked` marker).
- The voice warms up at startup, so the first reply no longer pays the slow first-generation cost. Measured on a 2-core cloud CPU: second launch load + warm-up 9.8 s (was 18.5–30 s before the first sentence).
- The voice uses half the logical cores (2–8 threads) instead of a fixed 4.
- While the voice is still loading the label says "Loading Cortana's voice…" instead of staying silent; `GET /api/status` adds `voiceReady`.
- The next sentence is synthesised while the current one plays again (1.5 waited for each sentence), still cancellable.
- Reminder balloons run in their own thread (the loop no longer blocks ~9 s per balloon) and a failed balloon is retried after 1 then 2 minutes and given up after 3 tries, instead of every 2 seconds.
- Older-turn recap now starts exactly where the sent history ends (it skipped one message).
- The release workflow works for any `v*` tag again (1.5 hard-coded the name, body and tag `v1.5.0`).

## [1.5.0] - 2026-11-01

### Added
- First setup asks for Normal/Expressive movement and PC voice, with previews and saved choices in Systems.
- Normal uses the old Expressive strength; Expressive adds stronger semantic expressions, asymmetric smirks and brief hand emphasis.
- Optional experimental reference voice: CPU ZipVoice-Distill int8 + Vocos; fast Piper and Windows fallback remain available.
- Rhubarb phonetic audio alignment for neural voices; SAPI retains its native visemes; envelope fallback remains available.
- Request IDs, server cancellation and queued speech abort; opt-in wake interruption while thinking/speaking with echo rejection.
- Restore saved chat on reload; bounded older-turn excerpts; relevant memory retrieval, editing and possible-conflict review.
- Windows reminder balloons with the browser closed, missed alerts on reopening, ten-minute snooze and recent timer alerts.
- Small CPU keyword spotter before Whisper; transcription, first-token, speech-preparation and playback latency measurements.
- 16 regression tests (80 total); browser, real 4B/9B, native Windows and packaged voice release checks.

### Limits
- Reference speech is experimental, can skip/mispronounce words, and is slower than Piper. No exact-match claim.
- Native synthesis may finish its current chunk after Stop; cancelled output is discarded. Already executed tools are not undone.
- Keep the launcher running for reminders. Windows notification settings and real-room microphone echo require desktop testing.

## [1.4.0] - 2026-11-01

### Added
- **Read your files**: PDF, Word (.docx), PowerPoint (.pptx) and text files, from the 📎 in Chat, by dropping them on the
  panel, from Memory → Documents, or a whole folder (PC only). "Summarise this", "what does the brief say about the deadline?",
  "quiz me on chapter 3": answers cite the document and page. Only the extracted text is kept, on the PC. Adds pypdf (BSD-3).
- **See your screen**: "what's this error on my screen?" captures the primary screen and the local Qwen model reads it
  (Qwen 3.5 takes images at every size). The screenshot is deleted straight away.
- **Clipboard**: "summarise what I copied", "fix this code I copied" (text or a copied image), "copy that to my clipboard".
  Every chat card has a **Copy** button.
- **Find files**: "where's my coursework PDF from last week?" searches Desktop, Documents, Downloads, OneDrive and more;
  "open number 1" / "read number 1". She never opens programs, scripts or shortcuts.
- **Calendar events**: "book study time Thursday at 3" saves the event, reminds you 10 minutes before, and shows an
  **Add to Google Calendar** button. Google Calendar events also get a reminder 10 minutes before.
- **Screen, clipboard and file access** switch in Systems. Cards for found files and new events, built from the data.
- `/api/documents`, `/api/events`; real-model and Windows checks in the Live check workflow; the release build now launches
  the real `Cortana.exe` and checks it before publishing. 18 new tests (64 total).

### Fixed
- **Invented weather**: the 4B model sometimes answered weather questions without checking. The app now fetches the forecast
  first and the model answers from it (4/4 faithful in the real-model check).
- The windowed exe would crash in `--headless` mode on its first status line (no console).

## [1.3.0] - 2026-11-01

### Added
- **Web search without a key**: real web results from Bing's RSS feed (DuckDuckGo results page as fallback), and she reads the
  top result page for the actual answer. Private/home-network addresses are never fetched.
- **Chat page**: the Chat tab is now the same holo panel as Tasks/Memory/Systems, with message bubbles, a typing indicator and
  code/table/weather cards inside the conversation. The reply caption under her matches.
- **Weather card every time**: built from the forecast data instead of depending on the model.
- **"Hey Cortana" more reliable**: fuzzy name matching on the PC (Whisper writes it as Katana, Courtana, Cortona…), a name hint
  for Whisper, thresholds that adapt to the mic and room, and bursts no longer dropped while one is being checked.
- **Fixed:** the 35B model's tag is `qwen3.5:35b` (was `qwen3.5:35b-a3b`, which doesn't exist, so the model picker hid it).
- Manual **Live check** workflow (real searches and wake phrases through real Whisper on Windows). 9 new tests (46 total).

## [1.2.0] - 2026-11-01

### Added
- **First-launch model choice**: the app no longer picks a model silently. On first launch the PC page opens
  "Choose your AI", lists the Qwen 3.5 models rated for this PC's graphics card (recommended starred, too-big disabled)
  and waits for Use/Download before loading anything. `chooseModel` in `/api/status`. 1 new test (38 total).

## [1.1.0] - 2026-11-01

### Added
- **Model recommendation & download**: detects GPU memory (nvidia-smi or the Windows display-adapter registry) and RAM,
  rates every Qwen 3.5 model (Fast / Good / Slow / Too big), marks the recommended one, and downloads models from Systems
  with a live progress bar. Too-big models can't be selected (enforced by the server). First run picks the recommended
  model, or the best one already installed.
- `GET/POST /api/models`; `app/hardware.py`; 5 new tests (37 total).
- **Downloadable `Cortana.exe`**: `.github/workflows/release.yml` runs the tests and builds the exe on a Windows runner,
  then attaches it to a GitHub release.

### Fixed
- **Calendar repeats across a clock change**: weekly events were expanded in the PC's local time, so after a
  BST/GMT change they moved by an hour and cancelled dates (EXDATE) still showed. Repeats are now expanded in the event's
  own time zone. Found by the Windows release build (UTC runner).
- **Hair rendering** (dark helmet, strands across the face, varying per load): hair now writes depth as a cut-out material.
- Validation messages (e.g. "too big for this PC") now reach the page instead of a generic "Invalid request".

## [1.0.0] - 2026-11-01

### Added
- **Streaming replies**: `/api/chat-stream` (NDJSON). She speaks each sentence as soon as it's generated.
- **Abilities (AI tools)**: timers, reminders, to-do list, long-term memory, weather (Open-Meteo), web search (DuckDuckGo,
  Wikipedia, optional Brave), PC media/volume/app controls (allow-list), read-only calendar (private iCal address).
- **Pages**: Mission Briefing (with "Read my briefing"), Objectives (live timer countdowns), Memory, Systems (all settings).
- **Natural voice**: Piper as a persistent process; stock voices; drop-in trained voices; Windows voice fallback;
  lip sync from audio loudness.
- **Alerts**: chime + spoken timer/reminder alerts.
- **"Hey Cortana" wake word** (local transcription of speech bursts).
- **Optional Tailscale** stable phone link.
- **Local storage** (`store.py`, SQLite): settings, memory, objectives, conversation log.
- **Holographic display panel** (CORTANA // DISPLAY): code with syntax colours and Copy, tables, lists; stays above the navigation.
- Offline test suite (32 tests), live check, AGENTS.md rulebook, full documentation, original animated artwork.

### Changed
- Default model **Qwen 3.5 9B** (4B automatic fallback / Fast option); context 6,144 tokens.
- System prompt: knows the current date/time, home town and remembered facts; confident tone; screen format example.
- Repository layout: `app/`, `build/`, `tests/`, `tools/voice-trainer/`, `docs/`.

### Fixed
- **Phone QR pairing** showed "Open Cortana using the QR code" when opened from a camera/scanner app (`SameSite=Strict` → `Lax`).
  Unpaired visitors now get a helpful page.
- **Hair/textures** sometimes rendered wrong until refresh (texture validation + automatic reload; graphics-context recovery;
  Back/Forward restore).
- Long replies squeezed into a tiny box: text follows the voice; code and tables go to the display panel.
- Weather weekday off by one west of UTC.

### Security
- Settings API never returns secrets; settings input validated; regression tests for pairing, origin checks and private files.

## [0.3.0] - 2026-11-01
- Display panel for code/tables (first version); date/time in prompt; reply text follows speech.

## [0.2.0] - 2026-10-31
- Single-file Windows app (PyInstaller): Ollama + Qwen 3.5 4B, whisper.cpp, Windows voice with viseme lip sync, 3D avatar,
  Cloudflare phone link with QR pairing.

## [0.1.0] - 2026-10-31
- Original single-page interface (`cortana.html`): hologram stage, sprite-sheet avatar, browser speech recognition.
