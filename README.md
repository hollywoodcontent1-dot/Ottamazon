# 🎬 JioHotstar CLI Downloader

A beautiful command-line tool to download TV series and movies from JioHotstar (Hotstar) with **maximum quality**, **proper naming**, and **embedded thumbnails**.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)

## ✨ Features

- 📺 **Download entire series** - Season by season or all at once
- 🎬 **Download movies** - Single video downloads supported
- 📊 **Live progress bar** - See real-time download progress
- 🏷️ **Smart naming** - Files named as `S01E01 Episode Title.mp4`
- 🖼️ **Thumbnail embedding** - Cover art embedded into video files
- 🧹 **Auto cleanup** - Removes temporary files after download
- 🔐 **Uses your login** - Works with your existing Firefox cookies

## 📋 Prerequisites

1. **Python 3.8+** - [Download Python](https://python.org)
2. **Firefox browser** - With active JioHotstar login
3. **ffmpeg** - For thumbnail embedding ([Download ffmpeg](https://ffmpeg.org/download.html))

## 🚀 Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/jiohotstar-cli-downloader.git
cd jiohotstar-cli-downloader

# Install dependencies
pip install -r requirements.txt
```

## 📖 Usage

### List all episodes in a series
```bash
python hotstar_dl.py "https://www.hotstar.com/in/shows/your-series/12345" --list
```

### Download a specific season
```bash
python hotstar_dl.py "https://www.hotstar.com/in/shows/your-series/12345" --season 1
```

### Download specific episodes
```bash
python hotstar_dl.py "https://www.hotstar.com/in/shows/your-series/12345" --season 2 --episodes 1-10
```

### Download all seasons
```bash
python hotstar_dl.py "https://www.hotstar.com/in/shows/your-series/12345" --all
```

### Download a movie
```bash
python hotstar_dl.py "https://www.hotstar.com/in/movies/your-movie/12345"
```

### Custom output directory
```bash
python hotstar_dl.py "URL" --season 1 --output "D:\My Videos"
```

## ⚙️ Options

| Option | Short | Description |
|--------|-------|-------------|
| `--list` | `-l` | List all episodes without downloading |
| `--season N` | `-s N` | Download specific season |
| `--episodes RANGE` | `-e RANGE` | Episode range (e.g., `1-10` or `5`) |
| `--all` | `-a` | Download all seasons |
| `--output PATH` | `-o PATH` | Custom output directory |
| `--debug` | `-d` | Enable debug output |

## 📁 Output Structure

```
Downloads/
└── Series Name/
    ├── S01E01 Episode Title.mp4
    ├── S01E02 Episode Title.mp4
    └── ...
```

## 🔧 Configuration

Edit `config.py` to customize:

```python
# Default output directory
OUTPUT_DIR = "~/Downloads/Hotstar"

# Video quality (best available by default)
VIDEO_QUALITY = "bestvideo+bestaudio/best"

# Enable/disable debug output
DEBUG = False
```

## ❓ Troubleshooting

### "Cookies not found" error
Make sure you're logged into JioHotstar in Firefox and the browser is closed before running.

### "WinError 32" on Windows
This is a Windows file locking issue. The script automatically retries - if it persists, try:
1. Close any video players
2. Disable real-time antivirus scanning for the download folder

### "ffmpeg not found"
Install ffmpeg and add it to your system PATH:
- **Windows**: Download from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/), extract, and add to PATH
- **Linux**: `sudo apt install ffmpeg`
- **macOS**: `brew install ffmpeg`

## 📄 License

MIT License - feel free to use and modify!

## 🙏 Credits

Built with:
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) - The powerful video downloader
- [ffmpeg](https://ffmpeg.org) - For thumbnail embedding

## ⚠️ Disclaimer

This tool is for personal use only. Please respect content creators and JioHotstar's terms of service. Only download content you have legitimate access to through your subscription.

---

Made with ❤️ for the JioHotstar community
