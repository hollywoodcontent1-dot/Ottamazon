# OttBox

Your multi-platform OTT downloader — download TV series and movies from multiple OTT platforms with maximum quality, proper episode naming, and embedded thumbnails.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)

---

## Supported Platforms

| Platform | Domain | Auth | Status |
|----------|--------|------|--------|
| JioHotstar | hotstar.com | Browser login | Supported |
| Zee5 | zee5.com | Browser login | Supported |
| SonyLIV | sonyliv.com | Browser login | Supported |
| MX Player | mxplayer.in | Free (no login) | Supported |
| Amazon MiniTV | amazon.in/minitv | Free (no login) | Supported |
| ShemarooMe | shemaroome.com | Browser login | Supported |

The tool auto-detects which platform a URL belongs to — just paste any supported URL and it works.

---

## Command Builder (Web UI)

Don't want to memorize commands? Use the web-based command builder:

### [https://mathinraj.is-a.dev/OttBox-Your-multi-platform-OTT-downloader](https://mathinraj.is-a.dev/OttBox-Your-multi-platform-OTT-downloader/)

Paste your URL from any supported platform, pick your options, and copy the generated command.

---

## Features

- **Multi-platform** — 6 OTT platforms supported with auto-detection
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

| Requirement | Purpose | Install |
|---|---|---|
| **Python 3.8+** | Runs the script | [python.org](https://python.org) |
| **ffmpeg** | Merges video+audio, embeds thumbnails | See [ffmpeg install](#installing-ffmpeg) below |
| **Firefox** (or Chrome/Edge) | Provides login cookies for authentication | Already installed on most systems |

> **Note:** For platforms that require login (JioHotstar, Zee5, SonyLIV, ShemarooMe), you must be logged in via your browser before running the tool. MX Player and Amazon MiniTV are free and don't need login.

---

## Installation

```bash
git clone https://github.com/mathinraj/OttBox-Your-multi-platform-OTT-downloader.git
cd OttBox-Your-multi-platform-OTT-downloader
pip install -r requirements.txt
```

---

## Usage

### List supported platforms

```bash
python hotstar_dl.py --platforms
```

### JioHotstar

```bash
# Download season 1
python hotstar_dl.py "https://www.hotstar.com/in/shows/your-series/12345" --season 1

# Download all seasons
python hotstar_dl.py "https://www.hotstar.com/in/shows/your-series/12345" --all

# Download a movie
python hotstar_dl.py "https://www.hotstar.com/in/movies/your-movie/12345"
```

### Zee5

```bash
# Download a show
python hotstar_dl.py "https://www.zee5.com/tvshows/details/show-name/0-6-12345" --all

# List episodes
python hotstar_dl.py "https://www.zee5.com/tvshows/details/show-name/0-6-12345" --list

# Download a movie
python hotstar_dl.py "https://www.zee5.com/movies/details/movie-name/0-0-12345"
```

### SonyLIV

```bash
# Download a show
python hotstar_dl.py "https://www.sonyliv.com/shows/show-name-12345" --season 1

# Download a movie
python hotstar_dl.py "https://www.sonyliv.com/movies/movie-name-12345"
```

### MX Player (Free — no login needed)

```bash
# Download a show
python hotstar_dl.py "https://www.mxplayer.in/show/show-name/season-1" --all

# Download a movie
python hotstar_dl.py "https://www.mxplayer.in/movie/movie-name"
```

### Amazon MiniTV (Free — no login needed)

```bash
# Download a show
python hotstar_dl.py "https://www.amazon.in/minitv/tp/show-name/season-1/..." --all
```

### ShemarooMe

```bash
# Download a movie
python hotstar_dl.py "https://www.shemaroome.com/movies/movie-name"
```

### Common options (work with all platforms)

```bash
# Specific episodes from a season
python hotstar_dl.py "URL" --season 2 --episodes 1-10

# Custom quality
python hotstar_dl.py "URL" --all --quality 720p

# Custom output folder
python hotstar_dl.py "URL" --season 1 --output "D:\My Videos"

# Use Chrome instead of Firefox for cookies
python hotstar_dl.py "URL" --all --browser chrome

# Debug mode
python hotstar_dl.py "URL" --all --debug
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
| `--platforms` | | List all supported platforms |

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
OUTPUT_DIR = Path.home() / "Downloads" / "OttBox"
VIDEO_QUALITY = "bestvideo+bestaudio/best"
BROWSER = "firefox"
```

---

## Installing ffmpeg

ffmpeg is required to merge video and audio streams and embed thumbnails.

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

---

## Troubleshooting

### "Cookies not found" or authentication error

- Make sure you are logged into the OTT platform in your browser
- Close the browser completely before running the script (some browsers lock the cookie file while open)
- If using Chrome/Edge, pass `--browser chrome` or `--browser edge`

### "Could not detect platform from URL"

- Make sure the URL is from one of the supported platforms
- Run `python hotstar_dl.py --platforms` to see the full list

### Download completes but says "Download failed"

This usually means ffmpeg is not installed. Install ffmpeg (see above), then re-run.

### "WinError 32" on Windows

Windows file locking issue. The script retries automatically, but if it persists:
1. Close any video players that might have the file open
2. Temporarily disable real-time antivirus scanning for the download folder

### Platform-specific notes

- **MX Player** and **Amazon MiniTV** are free — no login needed
- **Zee5** free content works without login; premium content requires a subscription
- **SonyLIV** requires an active subscription for most content
- **ShemarooMe** requires a subscription for premium content

---

## How It Works

1. Auto-detects the OTT platform from the URL
2. Reads your browser cookies to authenticate (if needed)
3. Fetches metadata (episode list, season info, titles) via yt-dlp
4. Downloads the best available video and audio streams separately
5. Merges them into a single `.mp4` file using ffmpeg
6. Embeds the episode thumbnail as cover art
7. Cleans up temporary files

---

## License

MIT — free to use and modify for personal use.

## Disclaimer

This tool is for personal use only. Respect content creators and platform terms of service. Only download content you have legitimate access to through your subscription.

---

Built with [yt-dlp](https://github.com/yt-dlp/yt-dlp) and [ffmpeg](https://ffmpeg.org).
