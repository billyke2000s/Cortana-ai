<div align="center">

<img src="docs/assets/hero.svg" alt="Cortana: a local holographic AI assistant" width="100%">

<br>

# Cortana AI

Cortana is a Windows desktop assistant with an animated 3D character. It uses Ollama for local chat, whisper.cpp for speech recognition and Piper for speech output. On a widescreen desktop, **Display mode** enlarges the hologram and transcript for a TV or second monitor.

Model inference and speech processing run on the Windows PC. Initial downloads, web and weather requests, calendar sync and optional phone pairing use the network.

[**Quick start**](#-quick-start) · [**Features**](#features) · [**How it works**](#-how-it-works) · [**Docs**](#-documentation) · [**For AI agents**](AGENTS.md)

</div>

---

## Features

| | Ability | Say something like… | Where it shows up |
|:-:|---|---|---|
| ⏱️ | **Timers** | *"Set a 10 minute timer for the pasta."* | Objectives page · chime + spoken alert |
| ⏰ | **Reminders** | *"Remind me to call mum at 6pm."* | Objectives page · spoken when due |
| ✅ | **To-do list** | *"Add 'order a keyboard' to my list."* · *"Mark the keyboard as done."* | Objectives page |
| 🧠 | **Long-term memory** | *"Remember my dog is called Max."* · *"Forget about the dog."* | Memory page · uses relevant saved facts |
| 🌦️ | **Weather** | *"What's the weather like tomorrow?"* | Mission Briefing |
| 🔎 | **Web search** | *"When was Halo released?"* | Display panel, with sources |
| 📄 | **Read your files** | Drop a PDF/Word/PowerPoint into Chat (📎) · *"Summarise this."* · *"What does the brief say about deadlines?"* · *"Quiz me on chapter 3."* | Chat · Memory → Documents |
| 🖥️ | **See your screen** | *"What's this error on my screen?"* · *"Explain what I'm looking at."* | Spoken + Chat (read by the local Qwen model) |
| 📋 | **Clipboard** | *"Summarise what I just copied."* · *"Fix this code I copied."* · *"Copy that to my clipboard."* | Chat card with **Copy** |
| 🗂️ | **Find files** | *"Where's my coursework PDF from last week?"* · *"Open number 1."* · *"Read number 2."* | Files card |
| 📅 | **Calendar** | *"What's on today?"* · *"Book study time Thursday at 3."* | Mission Briefing · event card with **Add to Google Calendar** · reminder 10 min before every event |
| 🎵 | **PC controls** | *"Pause the music."* · *"Volume up."* · *"Open calculator."* | Acts on your PC (fixed allow-list) |
| 💻 | **Code & tables** | *"How do I build a table in Python?"* | Display panel with **Copy** |
| 🎛️ | **Model picker** | **Systems** → pick from models rated *Fast / Good / Slow / Too big* for your GPU | Recommended model ★, one-click download |
| 📰 | **Daily briefing** | Tap **Mission Briefing → Read my briefing**, or set a time in **Systems** and she reads it herself | Weather, events and objectives, spoken |
| 🔔 | **She speaks first** | New documents in your folders, finished downloads (opt-in), calendar heads-ups | Spoken + Windows pop-up |
| 📝 | **Make files** | *"Turn these notes into a Word document."* · *"Make a CSV of my expenses."* | Approval card → Documents\\Cortana |
| 🧮 | **Exact numbers** | *"What's 17% of 230?"* · *"Total the Sales column in sales.csv."* | Spoken + Chat |
| 🧹 | **Tidy folders** | *"Tidy my downloads."* | Approval card with the move plan · duplicates listed, never deleted |
| 🩺 | **PC health** | *"Why is my PC so slow?"* · *"Something keeps crashing."* | Disk, memory, CPU, biggest programs, recent crashes |
| ✉️ | **Email drafts** | *"Email my landlord that the boiler is fixed."* | Approval card → draft in your mail app (you press Send) |
| 🖼️ | **Pictures** | 📎 a screenshot or photo · *"What does this error mean?"* | Read by the local Qwen model, not saved |
| 🖱️ | **Full access** (opt-in, PC only) | *"Play something chill on Spotify."* · *"Install VLC."* · *"Turn on dark mode."* | She runs approved commands, or uses the mouse and keyboard herself after you approve the task · press Escape to stop desktop control |
| 🤖 | **OpenJarvis brain** (opt-in, PC) | Systems → Brain → OpenJarvis · *"Check my email."* · *"Research the best budget GPUs and summarise."* | Your local OpenJarvis does the work with its tools, connectors and agents; Cortana speaks and shows it · with Full access on, OpenJarvis gets full PC control **without asking first** |
| 🧠 | **Deep thinking** | 🧠 in Chat, or *"Think carefully about which laptop to buy."* | Slower, more careful answers |

> Abilities can be switched off in **Systems** (*Screen, clipboard and file access* has its own switch). File search opens only files she just found or made, and refuses programs, scripts and shortcuts. Optional **Full access** separately supports approved commands and desktop tasks on the PC; it is off by default. Screenshots and pictures go to the local AI.

---

## 🧬 How it works

<div align="center">
<img src="docs/assets/pipeline.svg" alt="Pipeline: you speak, Whisper transcribes, Qwen streams, sentences are split, Piper speaks, the mouth follows the audio" width="100%">
<br><br>
<img src="docs/assets/architecture.svg" alt="Architecture: browser and phone connect to the local gateway, which uses Ollama, Whisper, Piper, SQLite and tools" width="100%">
</div>

<details>
<summary><b>🔬 The 20-second technical tour</b></summary>
<br>

1. **`launcher.py`** opens the WebView2 desktop window, starts a loopback server, and starts the model, microphone recognition, speech output and phone pairing independently.
2. **`server.py`** is the only door in. It serves the page, checks every request (local PC, or a phone paired via QR cookie), and blocks cross-site requests and private files.
3. **`runtime.py`** sends your conversation to **Ollama** with a list of **tools**. As the model streams, a sentence splitter turns text into spoken sentences, and anything meant for the eyes (after a `[[SCREEN]]` marker, or any code or table) goes to the display panel instead.
4. **`tools.py`** runs the abilities; **`store.py`** keeps memory, objectives and settings in a local SQLite file.
5. **`voice.py`** keeps **Piper** running for fast speech, or uses the selected CPU reference voice via `neural.py`; Windows remains a fallback. Rhubarb aligns mouth poses from neural audio.
6. **`app.js`** plays sentences back to back while the next ones are generated; **`avatar.js`** moves the 3D character's jaw, lips, eyes and head from the audio.

Full details: [ARCHITECTURE.md](docs/ARCHITECTURE.md) · [API.md](docs/API.md) · [SPECIFICATION.md](docs/SPECIFICATION.md)
</details>

---

## 📸 Interface

<table>
<tr>
<td align="center"><img src="docs/assets/screens/home.png" width="220" alt="Home"><br><b>Home</b></td>
<td align="center"><img src="docs/assets/screens/display.png" width="220" alt="Display panel with code"><br><b>Display panel</b></td>
<td align="center"><img src="docs/assets/screens/briefing.png" width="220" alt="Mission Briefing"><br><b>Mission Briefing</b></td>
</tr>
<tr>
<td align="center"><img src="docs/assets/screens/objectives.png" width="220" alt="Objectives with live timer"><br><b>Objectives</b></td>
<td align="center"><img src="docs/assets/screens/memory.png" width="220" alt="Memory"><br><b>Memory</b></td>
<td align="center"><img src="docs/assets/screens/systems.png" width="220" alt="Systems settings"><br><b>Systems</b></td>
</tr>
</table>
<table><tr><td align="center"><img src="docs/assets/screens/setup.png" width="220" alt="First setup with expression and PC voice choices"><br><b>First setup</b></td><td align="center"><img src="docs/assets/screens/voices.png" width="220" alt="Normal or Expressive and PC voice settings"><br><b>Voice and expression</b></td></tr></table>
<sub>Screenshots refreshed for 1.5 using demo data and silent test speech. They show the interface, not a voice-quality test.</sub>

---

## 🚀 Quick start

> **You need:** Windows 10 or 11 and the Microsoft Edge WebView2 Runtime. Cortana can fetch [Ollama](https://ollama.com) on first launch. A 4B model is a starting point for an 8 GB GPU.

### Option A: build the one-file app

```powershell
git clone https://github.com/billyke2000s/cortana-ai.git
cd cortana-ai
python build/build_cortana.py        # installs PyInstaller and dependencies if needed
dist\Cortana.exe
```

### Option B: run from source

```powershell
pip install -r requirements.txt
python app/launcher.py
```

**First launch.** Pick a model when Cortana asks. Missing components download as needed. If a component fails, the window reports which one needs attention. Technical details are in `%LOCALAPPDATA%\CortanaAI\startup-error.log`.

**TV or second monitor.** Move the Cortana window onto that screen, maximise it, and choose **Display mode**. The enlarged view shows the hologram, transcript, status and mic. Press **Escape** or choose **Exit display mode** to return to the desktop controls.

<details>
<summary><b>📱 Use it on your phone</b></summary>
<br>

1. Start Cortana on the PC. Open the menu and look for the pairing QR code once the phone connection is ready.
2. Scan it with your phone camera and open the link.
3. Allow the microphone when asked. Add it to your home screen for an app-like feel.

- **Default:** a temporary Cloudflare HTTPS link. A new QR code appears on each launch.
- **Stable link:** install and sign in to [Tailscale](https://tailscale.com) on the PC and phone, then choose **Systems → Phone connection → Tailscale**.

The QR code grants access to your assistant. Keep it private.
</details>

<details>
<summary><b>🎙️ Use your own voice</b></summary>
<br>

Cortana speaks with [Piper](https://github.com/rhasspy/piper) voices. Pick a stock voice in **Systems**, or train one on **your own recordings** with the included [Voice Trainer](tools/voice-trainer/README.md) (local, GPU):

1. Train and export `en_GB-myvoice-medium.onnx` + `.onnx.json`.
2. Copy both into `%LOCALAPPDATA%\CortanaAI\voices\`.
3. Restart Cortana and choose the voice in **Systems**.

⚠️ Only train on **your own voice, or a voice you have explicit permission to use**. Cloning someone else's voice (including game characters' voice actors) is not supported by this project.
</details>

<details>
<summary><b>📅 Connect your calendar</b></summary>
<br>

Google Calendar → **Settings** → your calendar → **Integrate calendar** → copy **"Secret address in iCal format"** → paste into **Systems → Calendar**. It's read-only, and it's stored only on your PC and never sent back to the page. Treat it like a password.
</details>

---

## 🔐 Privacy & security

| | |
|---|---|
| 🏠 **Local by default** | AI, speech recognition, voice, memory and settings all run and stay on your PC (`%LOCALAPPDATA%\CortanaAI`). |
| 🌐 **What goes online** | Only the abilities you use: weather (Open-Meteo), search (Bing / DuckDuckGo results and the top result page, Wikipedia; no key needed, Brave optional), your calendar address, first-run downloads, and the phone link. |
| 📱 **Phone access** | HTTPS only, paired with a per-launch secret in the QR code (`HttpOnly; Secure; SameSite=Lax` cookie). Unpaired devices see a pairing page. |
| 🛡️ **Hardening** | Origin check on every POST, a fixed whitelist of served files, all AI output HTML-escaped, PC controls limited to a fixed list, files opened only from her own search results (never programs), whole folders addable only on the PC, and secrets never returned by the API. |

Full threat model and rules: [SECURITY.md](SECURITY.md).

---

## 🗂️ Project layout

```text
cortana-ai/
├── app/                    # the application (bundled into Cortana.exe)
│   ├── launcher.py         # entry point: window, QR, starts everything
│   ├── server.py           # HTTP gateway: auth, API, streaming
│   ├── runtime.py          # AI orchestration, streaming, prompt, Ollama/Whisper/tunnel lifecycle
│   ├── tools.py            # abilities the AI can call
│   ├── files.py            # documents, file search, screen and clipboard
│   ├── store.py            # SQLite: settings, memory, objectives, documents, events, conversation log
│   ├── voice.py            # Piper + Windows voice
│   ├── hardware.py         # GPU/RAM detection, model ratings and recommendation
│   ├── speech.ps1          # Windows voice with mouth timings
│   ├── index.html · app.js · pages.js · avatar.js · responsive.css · mic-worklet.js
│   ├── vendor/             # three.js (MIT)
│   └── assets/             # cortana.glb (3D model) + rig.json (bone axes)
├── build/build_cortana.py  # builds dist/Cortana.exe
├── tests/                  # offline suite (no GPU/internet) + live check
├── tools/voice-trainer/    # train a Piper voice from your own recordings
├── docs/                   # full documentation + animated artwork
├── AGENTS.md               # rules for AI coding agents (read before changing anything)
├── SECURITY.md · CHANGELOG.md
└── requirements*.txt
```

---

## 📚 Documentation

| Document | What's inside |
|---|---|
| [**AGENTS.md**](AGENTS.md) | The rulebook for AI coding agents and humans: invariants, contracts, checklists, common mistakes |
| [PROJECT.md](docs/PROJECT.md) | Goals, non-goals, principles |
| [SPECIFICATION.md](docs/SPECIFICATION.md) | Exactly how every feature behaves |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Components, threads, data flow, startup, storage |
| [API.md](docs/API.md) | Every HTTP endpoint and stream event |
| [DEVELOPMENT.md](docs/DEVELOPMENT.md) | Setup, running from source, building, conventions, how-tos |
| [TESTING.md](docs/TESTING.md) | Offline suite, live check, manual checklist |
| [SECURITY.md](SECURITY.md) | Threat model and security rules |
| [STATUS.md](docs/STATUS.md) | What's done, what's verified, known issues, roadmap |
| [DECISIONS.md](docs/DECISIONS.md) | Why things are the way they are (decision records) |
| [CHANGELOG.md](CHANGELOG.md) | History |

---

## 🧪 Tests

```bash
python -m unittest discover -s tests -v
```

The offline tests cover the gateway, request handling, local data and startup failure recovery. See [release verification](docs/STATUS.md) for observed results and [TESTING.md](docs/TESTING.md) for Windows checks. Contributors can find project conventions in [AGENTS.md](AGENTS.md).

---

## 🙏 Credits & disclaimer

- **AI:** [Qwen 3.5](https://qwenlm.github.io/) via [Ollama](https://ollama.com) · **Speech recognition:** [whisper.cpp](https://github.com/ggml-org/whisper.cpp) · **Voice:** [Piper](https://github.com/rhasspy/piper) · **3D:** [three.js](https://threejs.org) (MIT) · **Weather:** [Open-Meteo](https://open-meteo.com) · **QR:** python-qrcode · **PDF text:** [pypdf](https://github.com/py-pdf/pypdf) (BSD-3-Clause) · **Phone link:** Cloudflare Quick Tunnels / Tailscale.
- **CPU speech:** [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) / [ZipVoice](https://github.com/k2-fsa/ZipVoice) (Apache-2.0), [Vocos](https://github.com/gemelo-ai/vocos) (MIT), [Rhubarb Lip Sync](https://github.com/DanielSWolf/rhubarb-lip-sync) (MIT). Voice notices are bundled; downloaded distributions retain their notices.
- **Cortana**, **Halo**, **UNSC** and **Master Chief** are trademarks of Microsoft. This is an unofficial, non-commercial fan project, not affiliated with or endorsed by Microsoft, 343 Industries or Bungie.
- **Repository visibility:** GitHub reported this repo public on 1 November 2026. This release does not change visibility. It contains the supplied character model and reference profile; see AGENTS.md for contributor restrictions.
- **Licence:** none has been chosen yet, so by default all rights are reserved by the author. Add a `LICENSE` file to change that.
