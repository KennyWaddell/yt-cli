# 🎬 YT-CLI

<p align="center">
  <b>English</b> • <b><a href="README.es.md">Leer en Español</a></b>
</p>

> **Ultralight Terminal Multimedia Client for Linux & Standalone Portable GUI for Windows**  
> Specifically engineered for resource-constrained systems (Intel Celeron, Atom, vintage ThinkPads, and PCs with 2 GB RAM). Compatible with Linux and Windows 8.1, 10, and 11 (plus Windows 7 SP1 via VxKex).

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
[![Platform: Linux & Windows](https://img.shields.io/badge/Platform-Linux%20%7C%20Windows-blue.svg)](#system-requirements)
[![Shell: Bash](https://img.shields.io/badge/Shell-Bash-green.svg)](#quick-installation-on-linux)
[![GUI: Python Tkinter](https://img.shields.io/badge/GUI-Tkinter%20(Windows)-orange.svg)](#windows-portable-standalone-usage)
[![Backend: MPV & yt-dlp](https://img.shields.io/badge/Backend-MPV%20%2B%20yt--dlp-red.svg)](#key-features)

<p align="center">
  <img src="assets/YT-CLITerminal.png" alt="YT-CLI Terminal Interface" width="750">
</p>
<p align="center">
  <img src="assets/windows-ltsb-benchmark.png" alt="YT-CLI Windows GUI + MPV Hardware Decoding on 2 GB RAM Celeron" width="750"><br>
  <sub><i><b>YT-CLI + MPV</b> (Windows 10 LTSB 2016 on Intel Celeron N2805, 1.45 GHz, 2 GB DDR3): 720p@30fps H.264 via <code>d3d11va</code> — <b>52% CPU</b>, <b>888 MB</b> total system RAM (+191 MB over 697 MB idle), <b>0 dropped frames</b>.</i></sub>
</p>
<p align="center">
  <img src="assets/brave-youtube-benchmark.jpg" alt="Brave + YouTube 720p30 VP9 on the same 2 GB RAM Celeron" width="750"><br>
  <sub><i><b>Same hardware with Brave + YouTube</b> (720p@30fps VP9): <b>90% CPU</b>, <b>1.3 GB (84%)</b> total system RAM, <b>469 / 1,813 dropped frames</b>.</i></sub>
</p>

---

## ⚡ The Problem It Solves

I built YT-CLI out of personal necessity: on my own low-spec Linux PC, opening YouTube inside Brave caused severe CPU spikes and system freezes.

Modern web browsers (Brave, Chrome, Firefox) typically consume between **900 MB and 1.4 GB of RAM** just to open YouTube, driving dual-core CPUs to **100% utilization** due to heavy JavaScript bundles, telemetry, and DOM rendering. On older machines, this results in stuttering, high temperatures, and dropped frames.

**YT-CLI** cuts the web browser entirely out of the equation:
* Instant plain-text search driven by **FZF**.
* Streams the multimedia feed directly to **MPV**.
* Hardware-agnostic GPU decoding (`--hwdec=auto-safe`: Intel VA-API, AMD Mesa, Nvidia NVDEC) capped at **H.264 (AVC) up to 30 fps** to protect legacy processors from taxing VP9 or AV1 software decoding.

| Metric | YouTube in Web Browser | YT-CLI + MPV |
| :--- | :--- | :--- |
| **RAM Consumption** | ~1,100 MB (1.1 GB) | **~75 MB - 110 MB** (90% savings) |
| **CPU Usage during Playback** | 80% - 100% (Thermal throttling & lags) | **15% - 25%** (Smooth 30/60 fps) |
| **Audio-Only Mode (Podcast/Music)** | 600 MB - 800 MB | **~25 MB** |
| **Privacy** | Tracking cookies & cloud analytics | **100% Private (Zero telemetry / Local-only history)** |

> **Test Environments:** Reference metrics measured on legacy dual-core iGPU hardware (H.264 720p@30fps via `d3d11va`/`vaapi`). Verified on **Debian Linux**, **Windows 10 (1607 LTSB)**, and **Windows 8.1** (`YT-CLI.exe` is built with Python 3.8.10; Windows 7 SP1 requires `VxKex`/`VxKex NEXT` because upstream `yt-dlp.exe` bundles Python 3.14).

---

## 🥊 How Does YT-CLI Differ from ytfzf?

If you are familiar with terminal tools like `ytfzf`, here is how `YT-CLI` compares:

1. **Zero Configuration Out-of-the-Box:** `ytfzf` requires extensive shell scripting and manual configuration files to throttle formats on older hardware. `YT-CLI` comes pre-configured with H.264 filters and safe hardware acceleration (`auto-safe`) from the first second.
2. **Unified Cross-Platform Suite:** `ytfzf` is limited to POSIX systems (Linux/macOS/BSD). `YT-CLI` provides both a pure Linux terminal CLI and a native, zero-install portable graphical application (`YT-CLI.exe`) for Windows 8.1, 10, and 11 (and Windows 7 SP1 with `VxKex`).
3. **Integrated Download & Playlist Manager:** While `ytfzf` focuses primarily on playback, `YT-CLI` includes a built-in download engine with destination folder selection (including mounted USB flash drives), automatic download resumption (`--continue`), MP3 audio extraction (320 kbps) with embedded cover art and ID3 tags, and MP4 video downloads.
4. **Creator & Channel Search Syntax:** Direct search inside specific YouTube channels by typing `@channel` or `@channel query`.
5. **UNIX Philosophy (No Terminal Graphics Hacks):** Tools that attempt to render thumbnails inside terminal emulators often suffer from distorted fonts, broken aspect ratios, and visual flickering during dynamic FZF filtering. Following the UNIX philosophy (*"Do one thing and do it well"*), `YT-CLI` keeps the Linux client purely text-based, instant, and distraction-free, reserving native visual cards for the Windows GUI.

---

## ✨ Key Features

* 🔍 **Interactive Search:** Filter videos in real time by title, duration, and uploader using `fzf`.
* 🎶 **Queue & Multi-Selection:** Mark multiple videos or songs with `Tab` (or `Ctrl+A` for all) in `fzf` to stream sequentially in MPV (`>` next / `<` prev) or download them in batch.
* 📋 **Smart Clipboard Detection:** If you copy a YouTube, TikTok, or Twitter/X link before launching `yt-cli`, it detects it and offers to open or download it immediately.
* 🔄 **Persistent Results & Safe Navigation:** When a video finishes (or you press `q`), the search list **reappears instantly**. If you select a video by mistake, option `[0]` lets you return to your results with zero delay.
* 📺 **Smart Resolution Selector:**
  * **720p HD at 30fps:** Optimal balance for laptop displays and low CPU usage (Default).
  * **1080p Full HD:** GPU-accelerated H.264 (with automatic fallback to 720p if H.264 is unavailable).
  * **480p / 360p:** For slow connections or lower CPU/power usage.
  * **Audio Only:** Ideal for podcasts, tutorials, or background music (~25 MB RAM).
* ⬇️ **Smart & Resumable Downloads:**
  * **Time Section Trimming (`--section` / `[9]`):** Download only the exact segment you need from long videos, concerts, or tutorials (e.g. `--section 00:10:00-00:25:00`).
  * **Chapter Splitting (`--split-chapters` / `-s`):** Automatically split albums, podcasts, and courses into separate individual tracks without re-encoding.
  * **Clean Text Transcripts (`-t` / `[t]`):** Extract subtitle transcripts into clean, readable `.txt` prose (and `.srt`) for studying or rapid reading without downloading video.
  * **Native Audio Formats:** Download in native **M4A/AAC** or **Opus** (direct stream copy from YT with official cover art, zero quality loss) or standard **MP3** (320k, 192k, 128k) and **FLAC**.
  * **Safe Download Archive:** Automatically keeps track of downloaded files (`--download-archive`), ensuring batch playlist and channel downloads skip already downloaded media without wasting bandwidth.
  * **Automatic Resumption:** Network drops automatically resume where they left off (`--continue`).
  * **Folder Selector:** Save directly to system folders, external USB flash drives, or custom paths.
  * **MP4 Videos:** Universally compatible H.264 up to 1080p with embedded thumbnails.
  * **Playlist Support:** Preview YouTube playlists to pick specific tracks (or select the whole playlist from the top option) and skip unavailable items cleanly during batch downloads.
* 🔄 **Built-in yt-dlp Updater:** Type `:u` or `:update` in the prompt (or run `yt-cli -u`) to instantly check and update `yt-dlp` to the latest official release whenever YouTube algorithms change.
* 📜 **Local History & Playback Resume:** Remembers up to 200 recent items (`yt-cli -H` or `:h`) with multi-select support and resumes playback at the exact second you left off (`--save-position-on-quit`). 100% private and stored locally.
* 🍪 **Browser Cookie Support:** Bypass age restrictions and bot check gates by passing session cookies from Brave, Chrome, Firefox, or Edge (`-c brave` / dropdown in GUI).
* 🌐 **Multilingual System (10 Languages):** Native internationalization (`en`, `es`, `zh`, `hi`, `ar`, `pt`, `fr`, `de`, `ru`, `ja`) with automatic OS language detection, dynamic search language (`youtube:lang=...`), runtime switcher (`:lang` / GUI dropdown), and CLI flag (`--lang`).
* ⏭️ **SponsorBlock Integration:** Automatically skip/remove sponsored segments on download (`-sb` / `--sponsorblock` + `--sb-profile basic|standard|all` on Linux, or profile selector in Windows GUI) and optionally mark segments as chapters in MPV (`--sb-mark`).
* 🎞️ **Flexible FPS & Fallback:** Supports `30`, `60`, or `Auto` FPS (`--fps` on Linux CLI, dropdown in Windows GUI) with clean resolution fallback for non-YouTube sites.
* 🪟 **Portable Windows GUI:** Standalone zero-install executable for Windows 8.1, 10, and 11 (7 SP1 via `VxKex`) with dark/light themes, live 0–100% progress bar, playlist table loading, Downloads view (play, resume, clear, delete), one-click folder open, built-in `Options -> Update yt-dlp`, Help dialog, and dedicated audio mode.
* 🔔 **Desktop Notifications:** Native non-blocking desktop notifications upon download completion.

---

## 📋 System Requirements

Requires standard Linux utilities:
* `bash` (v4.0+)
* `yt-dlp` (Multimedia extraction engine)
* `fzf` (Interactive terminal search engine)
* `mpv` (High-performance media player)
* `ffmpeg` (Audio conversion and packaging)

### Dependency Installation:

* **Debian / Ubuntu / antiX / Linux Mint:**
  ```bash
  sudo apt update && sudo apt install yt-dlp fzf mpv ffmpeg
  ```

> [!TIP]
> On distributions like Debian, Ubuntu LTS, or Linux Mint, the `yt-dlp` version in `apt` repositories may be outdated compared to frequent YouTube API updates. If you experience extraction errors, install `yt-dlp` via `pipx` or use its official binary:
> ```bash
> # Recommended via pipx:
> sudo apt install pipx && pipx install yt-dlp
> # Or standalone official binary:
> sudo wget https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp -O /usr/local/bin/yt-dlp && sudo chmod a+rx /usr/local/bin/yt-dlp
> ```

* **Arch Linux / Manjaro:**
  ```bash
  sudo pacman -S yt-dlp fzf mpv ffmpeg
  ```
* **Fedora:**
  ```bash
  sudo dnf install yt-dlp fzf mpv ffmpeg
  ```

---

## 🚀 Quick Installation on Linux

1. Clone the repository:
   ```bash
   git clone https://github.com/KennyWaddell/yt-cli.git
   cd yt-cli
   ```

2. Run the installer:
   ```bash
   chmod +x install.sh
   ./install.sh
   ```

The installer respects your system configuration:
1. Installs the binary to `~/.local/bin/yt-cli`.
2. Installs language packs to `~/.local/share/yt-cli/lang/`.
3. Registers the application menu entry with official icon (`~/.local/share/applications/yt-cli.desktop`).
4. Asks before creating any desktop shortcuts (never creates them forcefully).
5. Uses an isolated configuration folder at `~/.config/yt-cli/` without modifying global `~/.config/yt-dlp/` dotfiles.

---

## 💻 Usage

### 1. Interactive Console (Recommended)
Run in any terminal:
```bash
yt-cli
```
1. Type keywords or paste a link.
2. Navigate with arrow keys and press `Enter` (or `Tab` / `Ctrl+A` to select multiple).
3. Choose your playback or download quality.

### 2. Direct Search or Channel Filtering
```bash
# General search:
yt-cli "linux kernel news"

# View recent videos from a channel:
yt-cli "@ThePrimeTimeagen"

# Search inside a specific channel:
yt-cli "@ThePrimeTimeagen neovim"
```

### 3. Podcast / Audio-Only Mode
```bash
yt-cli -a "lofi hip hop radio"
```

### 4. Direct Link Downloads
```bash
# Download video in MP4 (720p H.264):
yt-cli -d "https://www.youtube.com/watch?v=..."

# Download song in MP3 (320 kbps):
yt-cli -m "https://www.youtube.com/watch?v=..."

# Supports TikTok, Twitter/X, Reels, etc.:
yt-cli -d "https://www.tiktok.com/@user/video/..."
```

### 5. Result Limits & Duration Filters (Linux CLI)
```bash
# Inside the interactive console:
:limit 100          # Set results per search (1-200, default 25)
:dur >15m           # Filter videos longer than 15 minutes (also >5m, >1h30m, <10m, off)

# Or from the terminal:
yt-cli --limit 100 --min-duration 1h "ambient music"
```

### 6. IPTV / M3U Player (BYOP) & Public Spotify Links
```bash
# Linux CLI — load your own .m3u/.m3u8 URL or local file (Enter reloads last playlist):
:iptv
:iptv https://example.com/playlist.m3u

# Linux CLI & Windows GUI — paste any public Spotify playlist, album, or track URL:
# (Extracts track names from public /embed/ and resolves audio via YouTube)
https://open.spotify.com/playlist/...
```

> **Known Limitations (v1.8):**
> * **IPTV (BYOP):** YT-CLI never bundles or pre-loads TV channels; you must provide your own `.m3u`/`.m3u8` URL or local file.
> * **Spotify links:** YT-CLI reads public `/embed/` metadata (~100-track cap) and plays/downloads matching audio from YouTube — Spotify-exclusive tracks/podcasts not available on YouTube cannot be played.
> * **Lyrics (LRCLIB):** Synced lyrics display live inside **MPV** (`lyrics_lrclib.lua`). When downloading music, optional embedded lyrics are written as metadata tags for dedicated music players (VLC/MPV do not render static audio metadata tags as subtitles).

### 7. Switching Languages
```bash
# Set language via command line:
yt-cli --lang en
yt-cli --lang es

# Or inside the interactive console, type:
:lang en
:lang es
```

---

## 🪟 Windows Portable Standalone Usage

<p align="center">
  <img src="assets/YT-CLI-Windows.gif" alt="YT-CLI Windows GUI" width="750">
</p>

<details>
<summary><b>📸 View Static Windows GUI Screenshots (Home, Search &amp; Playback)</b></summary>
<br>
<p align="center">
  <img src="assets/gui-home.jpg" alt="YT-CLI Windows GUI - Home" width="700"><br>
  <sub><i>Clean startup screen</i></sub>
</p>
<p align="center">
  <img src="assets/gui-search.jpg" alt="YT-CLI Windows GUI - Search &amp; Sort" width="700"><br>
  <sub><i>Search results sorted by duration</i></sub>
</p>
<p align="center">
  <img src="assets/gui-playing.jpg" alt="YT-CLI Windows GUI - Video Playback" width="700"><br>
  <sub><i>Hardware-accelerated playback (<code>d3d11va</code>) in MPV</i></sub>
</p>
</details>

YT-CLI provides an official, native standalone package for **Windows 8.1, 10, and 11 (64-bit)**. It does not require installing Python, configuring dependencies, or modifying system `PATH`. *(On **Windows 7 SP1**, `YT-CLI.exe` and `mpv.exe` run natively, while upstream `yt-dlp.exe` requires **VxKex / VxKex NEXT** due to Python 3.14 DLL dependencies.)*

### Quick Steps:
1. Go to [**Releases**](https://github.com/KennyWaddell/yt-cli/releases) and download **`YT-CLI-Windows-Portable.zip`** (every release is compiled transparently in GitHub Actions with `SHA256.txt` verification and automated VM smoke tests).
2. Extract the `.zip` archive to any folder.
3. Double-click **`YT-CLI.exe`** to launch immediately.
4. *(Optional)* Right-click `YT-CLI.exe` -> *Send to* -> *Desktop (create shortcut)*.

> **Security & Cookies Note:** YT-CLI never reads, copies, or stores your browser cookies in plaintext files—session cookies are delegated directly in-memory to `yt-dlp --cookies-from-browser`. See [CONTRIBUTING.md](CONTRIBUTING.md) and `tests/` for automated CI checks.

---

## ⌨️ MPV Player Shortcuts

| Key | Action |
| :--- | :--- |
| `q` | Close video and return instantly to search results |
| `Space` | Pause / Resume |
| `f` | Toggle Fullscreen |
| `9` / `0` | Decrease / Increase Volume |
| `←` / `→` | Seek backward / forward 5 seconds |
| `>` / `<` | Next / Previous video in playback queue |
| `i` | Show resolution, fps, and active codec on-screen |
| `Shift + i` | Full technical statistics (GPU acceleration, dropped frames, cache) |

---

## ❓ Frequently Asked Questions (FAQ)

<details>
<summary><b>1. Why not just use a web browser with uBlock Origin?</b></summary>
<br>
Ad blockers are fantastic, but they do not eliminate the underlying Chromium or Gecko browser engine. The browser still has to parse megabytes of complex JavaScript, compute layout reflows on the DOM tree, and manage dozens of multi-process tabs. On budget machines (2 to 4 GB RAM, dual-core CPU), this causes memory usage exceeding 1 GB and heavy CPU throttling. <b>YT-CLI + MPV</b> streams raw hardware-decoded multimedia without browser bloat, using only ~75 MB of RAM.
</details>

<details>
<summary><b>2. Why doesn't YT-CLI include thumbnail preview in Linux terminal?</b></summary>
<br>
Adhering to the UNIX philosophy (<i>"Do one thing and do it well"</i>) and technical reliability: standard Linux terminal emulators (such as <code>xfce4-terminal</code>, GNOME Terminal, or unpatched Alacritty) display Unicode block characters or protocols like Kitty/Sixel inconsistently, resulting in vertical stretching, line wrapping artifacts, and visual flickering during dynamic FZF searches. For visual cards and rich thumbnails, YT-CLI provides a native Windows GUI; while the Linux client is engineered to be rock-solid, lightning-fast, and 100% usable even over SSH or pure TTYs.
</details>

<details>
<summary><b>3. Does it run on legacy hardware (Intel Celeron, Atom, ThinkPads with 2 GB RAM)?</b></summary>
<br>
Yes, absolutely. YT-CLI was designed specifically for low-resource computers. By defaulting to H.264 (AVC) video capped at 30 fps with <code>--hwdec=auto-safe</code>, it prevents the CPU from melting under modern VP9 or AV1 software decoding. It also includes 480p and 360p modes and a dedicated audio mode consuming only ~25 MB of RAM.
</details>

<details>
<summary><b>4. How do I switch the interface and search language?</b></summary>
<br>
YT-CLI supports 10 languages out of the box (<code>en</code>, <code>es</code>, <code>zh</code>, <code>hi</code>, <code>ar</code>, <code>pt</code>, <code>fr</code>, <code>de</code>, <code>ru</code>, <code>ja</code>) and automatically detects your OS language:
<ul>
  <li>On Windows GUI: pick your language from the top-right dropdown.</li>
  <li>Inside the Linux interactive prompt: type <code>:lang</code> (or <code>:lang pt</code>, <code>:lang fr</code>, etc.).</li>
  <li>From the Linux terminal on launch: run <code>yt-cli --lang en</code> (or any supported code).</li>
</ul>
Your choice is persisted in <code>~/.config/yt-cli/config</code>.
</details>

<details>
<summary><b>5. How do I bypass age restrictions or bot detection gates?</b></summary>
<br>
You can pass session cookies from your browser so YouTube recognizes your logged-in session securely:
<ul>
  <li>In interactive prompt: type <code>:c</code> and enter your browser name (e.g. <code>brave</code> or <code>firefox</code>).</li>
  <li>From terminal launch: run <code>yt-cli -c brave "search keywords"</code> or <code>yt-cli -c /path/to/cookies.txt</code>.</li>
  <li><b>Windows note:</b> Modern Chromium browsers (Brave, Chrome, Edge) enforce DPAPI App-Bound Encryption on cookies (<code>yt-dlp#10927</code>). Use <b>Firefox</b> in the Cookies dropdown (or <code>None</code> for public videos).</li>
</ul>
</details>

<details>
<summary><b>6. What should I do if YouTube updates its API and videos stop loading?</b></summary>
<br>
YouTube updates its cipher signatures periodically. You never need to reinstall YT-CLI; you only need to update the <code>yt-dlp</code> backend:
<pre><code># If installed via pipx:
pipx upgrade yt-dlp

# If using standalone official binary:
sudo yt-dlp -U
</code></pre>
<p>On the Windows GUI, simply open <b>Options → Update yt-dlp</b>.</p>
</details>

<details>
<summary><b>7. How can I contribute a translation to my language?</b></summary>
<br>
Community translations are warmly welcomed! The localization system is modular and flat:
<ol>
  <li>For Linux CLI: open <code>lang/</code>, copy <code>lang/en.sh</code> (e.g., <code>lang/it.sh</code> for Italian, <code>lang/ko.sh</code> for Korean, etc.), and translate the strings while keeping variable names intact. <code>bin/yt-cli</code> discovers new <code>.sh</code> packs automatically!</li>
  <li>For Windows GUI: add your language entry inside <code>windows/locales_data.py</code>.</li>
  <li>Submit a <b>Pull Request</b> on GitHub to include it in the next release!</li>
</ol>
</details>

---

## 🗺️ Roadmap

- [x] Resumable download support (`-c` / `--continue`).
- [x] Interactive destination folder selector (local storage, mounted USB drives, custom paths).
- [x] Multi-selection queue in FZF (`Tab` key).
- [x] Smart clipboard detection and desktop notifications.
- [x] Local history with playback position resumption (`--save-position-on-quit` & `--watch-later-options=start`).
- [x] Browser session cookies support (Brave, Firefox, Chrome, Edge).
- [x] Cross-platform native standalone GUI for **Windows 7 / 8.1 / 10 / 11**.
- [x] Standalone PyInstaller build script for portable `YT-CLI.exe`.
- [x] Isolated dotfiles (`~/.config/yt-cli`) and desktop privacy etiquette (v1.2).
- [x] Hardware-agnostic GPU acceleration (`--hwdec=auto-safe`: Intel VA-API, AMD Mesa, Nvidia NVDEC) with 720p/1080p unlock (v1.2).
- [x] Wayland (`wl-paste`) and X11 (`xclip` / `xsel`) clipboard detection (v1.2).
- [x] Creator & channel search filtering (`@channel` or `@channel query`) (v1.2).
- [x] Modular multilingual internationalization: 10 languages + automatic discovery of community packs in `lang/` and `windows/locales_data.py` (v1.5).
- [x] Integrated `yt-dlp` self-updater on Linux CLI (`-u` / `:u`).
- [x] Optional SponsorBlock integration (`-sb` / `--sponsorblock` on Linux, checkbox in Windows GUI) (v1.5).
- [x] SponsorBlock profile presets & `--sponsorblock-mark` chapters in MPV (v1.6).
- [x] Local channel autocomplete & quick channel jump from results (v1.6).
- [x] GitHub Build Provenance Attestation (`actions/attest-build-provenance`) + CI parity tests (v1.6).
- [x] Windows GUI Downloads view (play, resume interrupted `.part`, open folder, clear list, delete) & visual playlist loading in table (v1.7).
- [x] Real-time 0–100% download progress bar, `HH:MM:SS` trimming (with local Win 7/8.1 TLS fallback), `Options -> Update yt-dlp`, one-click Open Folder button, and built-in Help dialog (v1.7).
- [x] Linux CLI search result limit (`:limit` / `--limit`) & duration filter (`:dur` / `--min-duration` / `--max-duration`), plus full 10-language parity across Windows GUI dialogs & sort headers (v1.7.1).
- [x] BYOP IPTV `.m3u`/`.m3u8` player with auto-reconnect, channel history & last-list memory; public Spotify playlist/album/track playback via YouTube (no `spotdl`); LRCLIB synced lyrics in MPV (`lyrics_lrclib.lua`) & optional metadata embedding; lightweight MPV options (`--af=dynaudnorm`, PiP `--ontop --autofit`, `--stream-record`); Windows System Tray minimize option (v1.8).

---

## 🤝 Contributing & Feedback

YT-CLI is under active development and continuously evolving. Feedback, bug reports, feature suggestions, code improvements, and new language packs are always welcome:
* Open an [**Issue**](https://github.com/KennyWaddell/yt-cli/issues) to report bugs or suggest improvements.
* Submit a **Pull Request** following [CONTRIBUTING.md](CONTRIBUTING.md).

---

## 📄 License

This project is licensed under the **GNU General Public License v3.0 (GPLv3)**. See the [LICENSE](LICENSE) file for details.  
Knowledge and software belong to the community.

---

## 👤 Author

Developed and maintained by **Kenny Waddell**  
* GitHub: [@KennyWaddell](https://github.com/KennyWaddell)  
* *Developed in collaboration and optimization with Antigravity (Google DeepMind).*
