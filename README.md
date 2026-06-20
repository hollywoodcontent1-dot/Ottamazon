# OttBox

Your multi-platform OTT downloader — download TV series and movies from OTT platforms with maximum quality, proper episode naming, and embedded thumbnails.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)

---

## Supported Platforms

| Platform | Status |
|----------|--------|
| JioHotstar (Hotstar) | Supported |
| More coming soon... | Planned |

---

## Command Builder (Web UI)

Don't want to memorize commands? Use the web-based command builder:

### [https://mathinraj.is-a.dev/OttBox-Your-multi-platform-OTT-downloader](https://mathinraj.is-a.dev/OttBox-Your-multi-platform-OTT-downloader/)

Just paste your URL, pick your options (season, quality, etc.), and copy the generated command directly into your terminal.

---

## Features

- Download entire series (all seasons or specific ones)
- Download individual episodes or movies
- Files named in standard format: `S01E01 Episode Title.mp4`
- Embedded cover art thumbnails in video files
- Live progress bar during downloads
- Skips already-downloaded files automatically
- Cleans up temporary files after completion
- Authenticates using your existing browser cookies

---

## Prerequisites

You need three things installed before using this tool:

| Requirement | Purpose | Install |
|---|---|---|
| **Python 3.8+** | Runs the script | [python.org](https://python.org) |
| **ffmpeg** | Merges video+audio, embeds thumbnails | See [ffmpeg install](#installing-ffmpeg) below |
| **Firefox** (or Chrome/Edge) | Provides login cookies for authentication | Already installed on most systems |

> **Important:** You must be logged into the OTT platform in your browser before running the tool. The script reads your browser cookies to authenticate downloads.

---

## Installation

```bash
git clone https://github.com/mathinraj/OttBox-Your-multi-platform-OTT-downloader.git
cd OttBox-Your-multi-platform-OTT-downloader
pip install -r requirements.txt
```

---

## Usage

### Download a specific season

```bash
python hotstar_dl.py "https://www.hotstar.com/in/shows/your-series/12345" --season 1
```

### Download specific episodes from a season

```bash
python hotstar_dl.py "https://www.hotstar.com/in/shows/your-series/12345" --season 2 --episodes 1-10
```

### Download all seasons

```bash
python hotstar_dl.py "https://www.hotstar.com/in/shows/your-series/12345" --all
```

### Download a single episode (by its direct URL)

```bash
python hotstar_dl.py "https://www.hotstar.com/in/shows/your-series/12345/episode-name/67890"
```

### Download a movie

```bash
python hotstar_dl.py "https://www.hotstar.com/in/movies/your-movie/12345"
```

### List all episodes (no download)

```bash
python hotstar_dl.py "https://www.hotstar.com/in/shows/your-series/12345" --list
```

### Custom output folder

```bash
python hotstar_dl.py "URL" --season 1 --output "D:\My Videos"
```

---

## Options

| Option | Short | Description |
|--------|-------|-------------|
| `--season N` | `-s N` | Download a specific season |
| `--episodes RANGE` | `-e RANGE` | Episode range (e.g., `1-10` or `5`) |
| `--all` | `-a` | Download all seasons |
| `--list` | `-l` | List available episodes without downloading |
| `--quality LEVEL` | `-q LEVEL` | Video quality: `best`, `4k`, `1080p`, `720p`, `480p`, `360p` (default: best) |
| `--browser NAME` | `-b NAME` | Browser for cookies: `firefox`, `chrome`, `edge`, `brave`, `opera`, `safari` (default: firefox) |
| `--output PATH` | `-o PATH` | Set a custom output directory |
| `--debug` | `-d` | Show detailed debug output |

---

## Output Structure

Downloads are organized into folders by series name:

```
~/Downloads/OttBox/
└── Breaking Bad/
    ├── S01E01 Episode Title.mp4
    ├── S01E02 Episode Title.mp4
    ├── S01E03 Episode Title.mp4
    └── ...
```

Movies are saved directly in the output folder:

```
~/Downloads/OttBox/
└── Movie Title.mp4
```

---

## Configuration

Open `hotstar_dl.py` and edit the config section at the top:

```python
# Default output directory
OUTPUT_DIR = Path.home() / "Downloads" / "OttBox"

# Video quality (max quality by default)
VIDEO_QUALITY = "bestvideo+bestaudio/best"

# Browser for cookies: "firefox", "chrome", or "edge"
# Can also be set via --browser flag in the command
BROWSER = "firefox"
```

If you use **Chrome** or **Edge** instead of Firefox, either change the `BROWSER` value above or pass `--browser chrome` in the command.

---

## Installing ffmpeg

ffmpeg is required to merge video and audio streams and embed thumbnails. Without it, downloads will fail at the merge step.

### Windows

**Option A — winget (recommended):**
```bash
winget install ffmpeg
```

**Option B — manual:**
1. Download from [gyan.dev/ffmpeg/builds](https://www.gyan.dev/ffmpeg/builds/) (get "essentials")
2. Extract to `C:\ffmpeg`
3. Add `C:\ffmpeg\bin` to your system PATH
4. Restart your terminal

### macOS

```bash
brew install ffmpeg
```

### Linux

```bash
sudo apt install ffmpeg        # Debian/Ubuntu
sudo dnf install ffmpeg        # Fedora
sudo pacman -S ffmpeg          # Arch
```

### Verify installation

```bash
ffmpeg -version
```

If this prints version info, you're good to go.

---

## Troubleshooting

### "Cookies not found" or authentication error

- Make sure you are logged into the OTT platform in your browser
- Close the browser completely before running the script (some browsers lock the cookie file while open)
- If using Chrome/Edge, update the `BROWSER` variable in the script

### Download completes but says "Download failed"

This usually means ffmpeg is not installed. The script downloads video and audio as separate streams, then uses ffmpeg to merge them. Without ffmpeg, the merge fails and you're left with two separate files.

**Fix:** Install ffmpeg (see above), then re-run.

### "WinError 32" on Windows

Windows file locking issue. The script retries automatically, but if it persists:
1. Close any video players that might have the file open
2. Temporarily disable real-time antivirus scanning for the download folder

### Slow downloads

The platform may throttle connections. The script uses retries — just let it run. You can also try running at off-peak hours.

---

## How It Works

1. Reads your browser cookies to authenticate with the OTT platform
2. Fetches metadata (episode list, season info, titles) via yt-dlp
3. Downloads the best available video and audio streams separately
4. Merges them into a single `.mp4` file using ffmpeg
5. Embeds the episode thumbnail as cover art
6. Cleans up temporary files

---

## License

MIT — free to use and modify for personal use.

## Disclaimer

This tool is for personal use only. Respect content creators and platform terms of service. Only download content you have legitimate access to through your subscription.

---

Built with [yt-dlp](https://github.com/yt-dlp/yt-dlp) and [ffmpeg](https://ffmpeg.org).
