#!/usr/bin/env python3
"""
OttBox — Your multi-platform OTT downloader
================================================
Download TV series and movies from OTT platforms with max quality,
proper naming (S01E01 format), and embedded thumbnails.

Supported platforms:
    - JioHotstar (Hotstar)
    - Zee5
    - SonyLIV
    - MX Player
    - Amazon MiniTV
    - ShemarooMe

Usage:
    python hotstar_dl.py <URL> --list           # List all episodes
    python hotstar_dl.py <URL> --season 1       # Download season 1
    python hotstar_dl.py <URL> --all            # Download all seasons
    python hotstar_dl.py <MOVIE_URL>            # Download a movie

Requirements:
    - Python 3.8+
    - yt-dlp (pip install yt-dlp)
    - ffmpeg in PATH
    - Browser with OTT platform login (for platforms that require it)

Author: https://github.com/mathinraj
License: MIT
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from urllib.parse import urlparse

# ============================================================================
# CONFIGURATION
# ============================================================================

OUTPUT_DIR = Path.home() / "Downloads" / "OttBox"

VIDEO_QUALITY = "bestvideo+bestaudio/best"

BROWSER = "firefox"

DEBUG = False

# ============================================================================
# PLATFORM REGISTRY
# ============================================================================

PLATFORMS = {
    "hotstar": {
        "name": "JioHotstar",
        "domains": ["hotstar.com"],
        "base_url": "https://www.hotstar.com",
        "needs_cookies": True,
        "series_patterns": ["/shows/", "/tv/"],
        "movie_patterns": ["/movies/", "/movie/"],
        "series_url_regex": r"/shows?/([^/]+)/",
    },
    "zee5": {
        "name": "Zee5",
        "domains": ["zee5.com"],
        "base_url": "https://www.zee5.com",
        "needs_cookies": True,
        "series_patterns": ["/tvshows/", "/tv-shows/", "/web-series/", "/kids/"],
        "movie_patterns": ["/movies/"],
        "series_url_regex": r"/(?:tvshows|tv-shows|web-series|kids)/(?:details/)?([^/]+)",
    },
    "sonyliv": {
        "name": "SonyLIV",
        "domains": ["sonyliv.com"],
        "base_url": "https://www.sonyliv.com",
        "needs_cookies": True,
        "series_patterns": ["/shows/", "/show/"],
        "movie_patterns": ["/movies/", "/movie/"],
        "series_url_regex": r"/shows?/([^/]+)",
    },
    "mxplayer": {
        "name": "MX Player",
        "domains": ["mxplayer.in"],
        "base_url": "https://www.mxplayer.in",
        "needs_cookies": False,
        "series_patterns": ["/show/"],
        "movie_patterns": ["/movie/"],
        "series_url_regex": r"/show/([^/]+)",
    },
    "amazonminitv": {
        "name": "Amazon MiniTV",
        "domains": ["amazon.in/minitv", "amazon.in"],
        "base_url": "https://www.amazon.in",
        "needs_cookies": False,
        "series_patterns": ["/minitv/tp/"],
        "movie_patterns": ["/minitv/tp/"],
        "series_url_regex": r"/minitv/tp/([^/]+)",
        "url_match": lambda u: "amazon.in/minitv" in u.lower() or "amazon.in/gp/video" in u.lower(),
    },
    "shemaroome": {
        "name": "ShemarooMe",
        "domains": ["shemaroome.com"],
        "base_url": "https://www.shemaroome.com",
        "needs_cookies": True,
        "series_patterns": ["/shows/", "/show/", "/tv-shows/"],
        "movie_patterns": ["/movies/", "/movie/"],
        "series_url_regex": r"/(?:shows?|tv-shows)/([^/]+)",
    },
}


def detect_platform(url: str) -> Optional[str]:
    """Auto-detect which OTT platform a URL belongs to."""
    parsed = urlparse(url.lower())
    domain = parsed.netloc.replace("www.", "")

    for key, plat in PLATFORMS.items():
        if "url_match" in plat and plat["url_match"](url):
            return key
        for d in plat["domains"]:
            if d in domain:
                return key
    return None


def get_platform_name(platform_key: str) -> str:
    return PLATFORMS.get(platform_key, {}).get("name", platform_key.title())


def is_series_url(url: str, platform_key: str) -> bool:
    lower = url.lower()
    plat = PLATFORMS.get(platform_key, {})
    for pat in plat.get("series_patterns", []):
        if pat in lower:
            return True
    return False


def is_movie_url(url: str, platform_key: str) -> bool:
    lower = url.lower()
    plat = PLATFORMS.get(platform_key, {})
    for pat in plat.get("movie_patterns", []):
        if pat in lower:
            return True
    return False


def extract_series_name_from_url(url: str, platform_key: str) -> Optional[str]:
    plat = PLATFORMS.get(platform_key, {})
    pattern = plat.get("series_url_regex")
    if pattern:
        m = re.search(pattern, url, re.IGNORECASE)
        if m:
            return safe_filename(m.group(1).replace('-', ' ').title())
    return None


def build_episode_url(ep_url: str, platform_key: str) -> str:
    """Build a full episode URL from a potentially relative one."""
    if ep_url and ep_url.startswith('http'):
        return ep_url
    base = PLATFORMS.get(platform_key, {}).get("base_url", "")
    if ep_url:
        return f"{base}{ep_url}"
    return ep_url


def platform_needs_cookies(platform_key: str) -> bool:
    return PLATFORMS.get(platform_key, {}).get("needs_cookies", True)


# ============================================================================
# ANSI COLORS
# ============================================================================

class Color:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"


def log(msg: str, level: str = "INFO"):
    colors = {
        "INFO": Color.CYAN,
        "OK": Color.GREEN,
        "WARN": Color.YELLOW,
        "ERR": Color.RED,
        "DBG": Color.DIM,
    }
    if level == "DBG" and not DEBUG:
        return
    c = colors.get(level, Color.RESET)
    print(f"{c}[{level}]{Color.RESET} {msg}")


def check_ffmpeg() -> bool:
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, timeout=10)
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def print_banner(platform_key: Optional[str] = None):
    plat_line = ""
    if platform_key:
        plat_line = f"  {get_platform_name(platform_key)}"
    print(f"""
{Color.MAGENTA}{Color.BOLD}\
 ╔══════════════════════════════════════════════════════════╗
 ║  📦  OttBox — Multi-platform OTT downloader              ║
 ║      Max Quality • Auto Thumbnails • Smart Naming          ║
 ╚══════════════════════════════════════════════════════════╝{Color.RESET}
{Color.CYAN}{plat_line}{Color.RESET}
""")


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def safe_filename(s: str) -> str:
    for c in r'<>:"/\|?*':
        s = s.replace(c, '')
    return re.sub(r'\s+', ' ', s).strip()[:180]


def run_ytdlp(args: List[str], show_progress: bool = True) -> bool:
    cmd = [sys.executable, "-m", "yt_dlp"] + args
    log("Running yt-dlp...", "DBG")

    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='replace',
        )

        for line in process.stdout:
            line = line.strip()
            if line:
                if '[download]' in line and '%' in line and show_progress:
                    print(f"\r   {Color.BLUE}{line[:75]}{Color.RESET}", end="", flush=True)
                elif 'ERROR' in line:
                    print(f"\n   {Color.RED}{line}{Color.RESET}")
                elif DEBUG and ('Merging' in line or 'Destination' in line):
                    print(f"\n   {Color.DIM}{line[:70]}{Color.RESET}")

        process.wait(timeout=60)
        print()
        return process.returncode == 0

    except Exception as e:
        log(f"yt-dlp error: {e}", "ERR")
        return False


def find_video_file(output_dir: Path, base_name: str) -> Optional[Path]:
    mp4 = output_dir / f"{base_name}.mp4"
    if mp4.exists():
        return mp4

    time.sleep(5)

    video_file = None
    audio_file = None

    for f in output_dir.iterdir():
        if not f.is_file():
            continue
        if base_name not in f.name:
            continue

        if f.suffix.lower() == '.mp4' and '.f' not in f.name.lower():
            return f

        if re.search(r'\.f\d+\.mp4$', f.name, re.IGNORECASE):
            video_file = f
        elif f.suffix.lower() in ['.m4a', '.aac', '.opus', '.webm']:
            audio_file = f
        elif re.search(r'\.f\d+\.m4a$', f.name, re.IGNORECASE):
            audio_file = f

        if '.temp' in f.name.lower() and f.stat().st_size > 10_000_000:
            target = output_dir / f"{base_name}.mp4"
            for _ in range(30):
                try:
                    f.rename(target)
                    return target
                except Exception:
                    time.sleep(1)

    if video_file and audio_file:
        log("Found unmerged video + audio streams, attempting manual merge...", "WARN")
        merged = manual_merge(video_file, audio_file, output_dir / f"{base_name}.mp4")
        if merged:
            return merged
    elif video_file and not audio_file:
        target = output_dir / f"{base_name}.mp4"
        try:
            video_file.rename(target)
            return target
        except Exception:
            return video_file

    return None


def manual_merge(video: Path, audio: Path, output: Path) -> Optional[Path]:
    if not check_ffmpeg():
        log("ffmpeg not found! Cannot merge video + audio.", "ERR")
        log("Install ffmpeg: https://ffmpeg.org/download.html", "ERR")
        log("Your files are saved separately:", "WARN")
        log(f"  Video: {video.name}", "WARN")
        log(f"  Audio: {audio.name}", "WARN")
        return None

    cmd = [
        "ffmpeg", "-y",
        "-i", str(video),
        "-i", str(audio),
        "-c", "copy",
        str(output),
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, timeout=300)
        if result.returncode == 0 and output.exists():
            log("Merge successful!", "OK")
            for _ in range(10):
                try:
                    video.unlink()
                    audio.unlink()
                    break
                except Exception:
                    time.sleep(1)
            return output
        else:
            log(f"Merge failed: {result.stderr.decode(errors='replace')[:100]}", "ERR")
    except Exception as e:
        log(f"Merge error: {e}", "ERR")

    return None


def find_thumbnail(output_dir: Path, base_name: str) -> Optional[Path]:
    m = re.search(r'(S\d{2}E\d{2,3})', base_name, re.IGNORECASE)
    ep_label = m.group(1).upper() if m else base_name

    for ext in ['.jpg', '.jpeg', '.png', '.webp']:
        thumb = output_dir / f"{base_name}{ext}"
        if thumb.exists():
            return thumb

    for f in output_dir.iterdir():
        if f.is_file() and f.suffix.lower() in ['.jpg', '.jpeg', '.png', '.webp']:
            if f.name.upper().startswith(ep_label) or base_name in f.name:
                return f

    return None


def embed_thumbnail(video: Path, thumb: Path) -> bool:
    log(f"Embedding thumbnail: {thumb.name}", "INFO")

    tmp_out = video.with_name(video.stem + ".__tmp__.mp4")
    backup = video.with_name(video.stem + ".backup.mp4")

    cmd = [
        "ffmpeg", "-y",
        "-i", str(video),
        "-i", str(thumb),
        "-map", "0",
        "-map", "1",
        "-c", "copy",
        "-disposition:v:1", "attached_pic",
        str(tmp_out),
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, timeout=120)

        if result.returncode != 0:
            log("ffmpeg failed", "WARN")
            return False

        for _ in range(20):
            try:
                video.rename(backup)
                tmp_out.rename(video)
                backup.unlink(missing_ok=True)
                thumb.unlink(missing_ok=True)
                log("Thumbnail embedded!", "OK")
                return True
            except Exception:
                time.sleep(1)

        return False

    except Exception as e:
        log(f"Embed error: {e}", "ERR")
        if tmp_out.exists():
            try:
                tmp_out.unlink()
            except Exception:
                pass
        if backup.exists() and not video.exists():
            try:
                backup.rename(video)
            except Exception:
                pass
        return False


def cleanup_temp_files(output_dir: Path, base_name: str):
    temp_markers = ['.faudio', '.fvideo', '.temp', '.part', '.f4', '.f5']
    for f in output_dir.iterdir():
        if f.is_file() and base_name in f.name:
            if any(m in f.name.lower() for m in temp_markers):
                try:
                    f.unlink()
                except Exception:
                    pass


# ============================================================================
# CONTENT FUNCTIONS
# ============================================================================

def build_cookie_args(platform_key: str) -> List[str]:
    """Build yt-dlp cookie arguments based on platform needs."""
    if platform_needs_cookies(platform_key):
        return ["--cookies-from-browser", BROWSER]
    return []


def fetch_metadata(url: str, platform_key: str) -> Dict:
    log("Fetching metadata...", "INFO")

    cmd = [
        sys.executable, "-m", "yt_dlp",
        *build_cookie_args(platform_key),
        "--flat-playlist", "-J", url,
    ]

    try:
        r = subprocess.run(
            cmd, capture_output=True, text=True,
            timeout=120, encoding='utf-8', errors='replace',
        )
        if r.returncode == 0:
            return json.loads(r.stdout)
        else:
            log(f"Fetch failed: {r.stderr[:200]}", "ERR")
    except Exception as e:
        log(f"Fetch error: {e}", "ERR")
    return {}


def is_movie(data: Dict, url: str, platform_key: str) -> bool:
    if data.get("_type") == "playlist" and len(data.get("entries", [])) > 0:
        return False
    if is_series_url(url, platform_key):
        return False
    if is_movie_url(url, platform_key):
        return True
    return True


def parse_series(data: Dict, url: str, platform_key: str) -> Tuple[str, List[Dict], Dict]:
    entries = data.get("entries", [])
    episodes = []
    seasons = {}

    has_numbering = any(
        e.get("season_number") and e.get("episode_number")
        for e in entries[:5]
    )

    for i, e in enumerate(entries):
        ep_url = e.get("url") or ""
        ep_id = e.get("id") or ""

        if not ep_id and ep_url:
            m = re.search(r'/(\d{7,})(?:/|$|\?)', ep_url)
            if m:
                ep_id = m.group(1)

        ep_url = build_episode_url(ep_url, platform_key)

        season_num = e.get("season_number")
        episode_num = e.get("episode_number")

        if not season_num:
            season_num = e.get("season") or 1
        if not episode_num:
            episode_num = i + 1

        ep = {
            "id": ep_id,
            "title": safe_filename(e.get("title", f"Episode {i + 1}")),
            "url": ep_url,
            "season": int(season_num),
            "episode": int(episode_num),
        }
        episodes.append(ep)

        s = ep["season"]
        if s not in seasons:
            seasons[s] = []
        seasons[s].append(ep)

    if not has_numbering:
        for s_num, s_eps in seasons.items():
            for idx, ep in enumerate(s_eps):
                ep["episode"] = idx + 1

    title = data.get("title") or data.get("series") or "Unknown"
    if title == "Unknown":
        extracted = extract_series_name_from_url(url, platform_key)
        if extracted:
            title = extracted

    return title, episodes, seasons


def fetch_episode_details(url: str, platform_key: str) -> Dict:
    log("Fetching episode details...", "DBG")
    cmd = [
        sys.executable, "-m", "yt_dlp",
        *build_cookie_args(platform_key),
        "--skip-download", "--print-json", url,
    ]
    try:
        r = subprocess.run(
            cmd, capture_output=True, text=True,
            timeout=120, encoding='utf-8', errors='replace',
        )
        if r.returncode == 0:
            return json.loads(r.stdout)
    except Exception:
        pass
    return {}


def extract_episode_info(url: str, data: Dict, platform_key: str) -> Dict:
    info = {
        "season": data.get("season_number"),
        "episode": data.get("episode_number"),
        "series": data.get("series"),
        "title": data.get("title") or data.get("episode") or "",
    }

    if not info["season"] or not info["episode"]:
        details = fetch_episode_details(url, platform_key)
        if details:
            info["season"] = info["season"] or details.get("season_number")
            info["episode"] = info["episode"] or details.get("episode_number")
            info["series"] = info["series"] or details.get("series")
            info["title"] = info["title"] or details.get("title") or ""

    if not info["season"]:
        m = re.search(r'[/\-]s(?:eason)?[_\-]?(\d+)', url, re.IGNORECASE)
        info["season"] = int(m.group(1)) if m else 1

    if not info["episode"]:
        m = re.search(r'[/\-]e(?:pisode)?[_\-]?(\d+)', url, re.IGNORECASE)
        if m:
            info["episode"] = int(m.group(1))

    if not info["series"]:
        extracted = extract_series_name_from_url(url, platform_key)
        if extracted:
            info["series"] = extracted

    return info


def download_single_episode(url: str, output_dir: Path, platform_key: str) -> bool:
    log("Detected: Series episode", "INFO")
    log("Fetching episode info for proper naming...", "INFO")

    data = fetch_metadata(url, platform_key)
    info = extract_episode_info(url, data, platform_key)

    series_name = safe_filename(info.get("series") or "Unknown Series")
    ep_title = safe_filename(info.get("title") or "Episode")
    season = info.get("season") or 1
    episode = info.get("episode")

    if episode:
        base_name = f"S{season:02d}E{episode:02d} {ep_title}"
    else:
        base_name = f"S{season:02d} {ep_title}"

    series_dir = output_dir / series_name
    series_dir.mkdir(parents=True, exist_ok=True)

    output_path = series_dir / f"{base_name}.mp4"
    if output_path.exists():
        log("Already downloaded, skipping", "WARN")
        return True

    log(f"Saving as: {base_name}.mp4", "INFO")
    log(f"Folder: {series_dir}", "INFO")

    args = [
        *build_cookie_args(platform_key),
        "-f", VIDEO_QUALITY,
        "--merge-output-format", "mp4",
        "-o", str(series_dir / f"{base_name}.%(ext)s"),
        "--no-part",
        "--file-access-retries", "50",
        "--retries", "20",
        "--write-thumbnail",
        "--convert-thumbnails", "jpg",
        url,
    ]

    run_ytdlp(args)
    time.sleep(5)

    video = find_video_file(series_dir, base_name)
    if video and video.exists():
        log(f"Downloaded: {video.name} ({video.stat().st_size // 1_000_000} MB)", "OK")
        thumb = find_thumbnail(series_dir, base_name)
        if thumb:
            embed_thumbnail(video, thumb)
        cleanup_temp_files(series_dir, base_name)
        return True

    log("Download failed", "ERR")
    return False


def list_episodes(title: str, seasons: Dict, platform_key: str):
    plat_name = get_platform_name(platform_key)
    print(f"\n{Color.BOLD}{Color.MAGENTA}📺 {title}{Color.RESET}  {Color.DIM}({plat_name}){Color.RESET}\n")

    total = sum(len(eps) for eps in seasons.values())
    print(f"   {total} episodes in {len(seasons)} season(s)\n")

    for season in sorted(seasons.keys()):
        eps = seasons[season]
        print(f"{Color.YELLOW}Season {season}{Color.RESET} ({len(eps)} episodes)")
        for ep in eps[:5]:
            print(f"   S{ep['season']:02d}E{ep['episode']:02d}  {ep['title'][:45]}")
        if len(eps) > 5:
            print(f"   ... and {len(eps) - 5} more")
        print()


def filter_episodes(episodes: List[Dict], season: Optional[int], ep_range: Optional[str]) -> List[Dict]:
    result = episodes

    if season is not None:
        result = [e for e in result if e["season"] == season]

    if ep_range:
        if "-" in ep_range:
            start, end = map(int, ep_range.split("-"))
            result = [e for e in result if start <= e["episode"] <= end]
        else:
            ep_num = int(ep_range)
            result = [e for e in result if e["episode"] == ep_num]

    return result


def download_movie(url: str, output_dir: Path, platform_key: str) -> bool:
    plat_name = get_platform_name(platform_key)
    log(f"Downloading movie from {plat_name}...", "INFO")

    data = fetch_metadata(url, platform_key)
    title = safe_filename(data.get("title", "Movie"))

    output_path = output_dir / f"{title}.mp4"
    if output_path.exists():
        log("Already downloaded, skipping", "WARN")
        return True

    output_dir.mkdir(parents=True, exist_ok=True)

    args = [
        *build_cookie_args(platform_key),
        "-f", VIDEO_QUALITY,
        "--merge-output-format", "mp4",
        "-o", str(output_dir / f"{title}.%(ext)s"),
        "--no-part",
        "--file-access-retries", "50",
        "--write-thumbnail",
        "--convert-thumbnails", "jpg",
        url,
    ]

    run_ytdlp(args)
    time.sleep(5)

    video = find_video_file(output_dir, title)
    if video and video.exists():
        log(f"Downloaded: {video.name}", "OK")
        thumb = find_thumbnail(output_dir, title)
        if thumb:
            embed_thumbnail(video, thumb)
        cleanup_temp_files(output_dir, title)
        return True

    log("Download failed", "ERR")
    return False


def download_episodes(episodes: List[Dict], output_dir: Path, platform_key: str):
    total = len(episodes)
    ok, fail = 0, 0

    plat_name = get_platform_name(platform_key)
    print(f"\n{Color.BOLD}📥 Downloading {total} episode(s) from {plat_name}{Color.RESET}")
    print(f"   {Color.CYAN}{output_dir}{Color.RESET}\n")
    print("=" * 60)

    for i, ep in enumerate(episodes):
        base_name = f"S{ep['season']:02d}E{ep['episode']:02d} {ep['title']}"
        output_path = output_dir / f"{base_name}.mp4"

        print(f"\n{Color.BOLD}[{i + 1}/{total}] {base_name}{Color.RESET}")

        if output_path.exists():
            log("Already exists, skipping", "WARN")
            ok += 1
            continue

        video_url = ep.get('url', '')
        if not video_url or not video_url.startswith('http'):
            base = PLATFORMS.get(platform_key, {}).get("base_url", "")
            video_url = f"{base}/{ep['id']}" if ep.get('id') else video_url

        args = [
            *build_cookie_args(platform_key),
            "-f", VIDEO_QUALITY,
            "--merge-output-format", "mp4",
            "-o", str(output_dir / f"{base_name}.%(ext)s"),
            "--no-part",
            "--file-access-retries", "50",
            "--retries", "20",
            "--write-thumbnail",
            "--convert-thumbnails", "jpg",
            video_url,
        ]

        log("Starting download...", "INFO")
        run_ytdlp(args)
        time.sleep(5)

        video = find_video_file(output_dir, base_name)

        if video and video.exists():
            log(f"Downloaded: {video.stat().st_size // 1_000_000} MB", "OK")
            ok += 1

            thumb = find_thumbnail(output_dir, base_name)
            if thumb:
                embed_thumbnail(video, thumb)

            cleanup_temp_files(output_dir, base_name)
        else:
            log("Download failed", "ERR")
            fail += 1

    print("\n" + "=" * 60)
    print(f"\n{Color.BOLD}📊 SUMMARY{Color.RESET}")
    print(f"   {Color.GREEN}✅ Downloaded: {ok}{Color.RESET}")
    if fail:
        print(f"   {Color.RED}❌ Failed: {fail}{Color.RESET}")
    print(f"   {Color.CYAN}📁 Location: {output_dir}{Color.RESET}\n")


def list_supported_platforms():
    print(f"\n{Color.BOLD}Supported Platforms:{Color.RESET}\n")
    for key, plat in PLATFORMS.items():
        cookie_tag = f"{Color.YELLOW}(login required){Color.RESET}" if plat["needs_cookies"] else f"{Color.GREEN}(free){Color.RESET}"
        domains = ", ".join(plat["domains"])
        print(f"  {Color.CYAN}{plat['name']:20s}{Color.RESET}  {domains:30s}  {cookie_tag}")
    print()


# ============================================================================
# MAIN
# ============================================================================

def main():
    os.system("")

    parser = argparse.ArgumentParser(
        description="📦 OttBox — Download series and movies from multiple OTT platforms",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Supported platforms:
  JioHotstar   hotstar.com           (login required)
  Zee5         zee5.com              (login required)
  SonyLIV      sonyliv.com           (login required)
  MX Player    mxplayer.in           (free)
  Amazon MiniTV amazon.in/minitv     (free)
  ShemarooMe   shemaroome.com        (login required)

Examples:
  %(prog)s "https://www.hotstar.com/in/shows/..." --season 1
  %(prog)s "https://www.zee5.com/tvshows/details/..." --all
  %(prog)s "https://www.sonyliv.com/shows/..." --list
  %(prog)s "https://www.mxplayer.in/show/..." --season 1
  %(prog)s "https://www.zee5.com/movies/details/..." 
  %(prog)s --platforms                  List supported platforms
        """,
    )

    parser.add_argument("url", nargs="?", help="OTT platform URL (series or movie)")
    parser.add_argument("-s", "--season", type=int, help="Season number to download")
    parser.add_argument("-e", "--episodes", help="Episode range (e.g., '1-10' or '5')")
    parser.add_argument("-a", "--all", action="store_true", help="Download all seasons")
    parser.add_argument("-l", "--list", action="store_true", help="List episodes only")
    parser.add_argument("-o", "--output", help="Output directory")
    parser.add_argument("-d", "--debug", action="store_true", help="Enable debug output")
    parser.add_argument("-q", "--quality",
                        choices=["best", "4k", "1080p", "720p", "480p", "360p"],
                        default="best",
                        help="Video quality (default: best)")
    parser.add_argument("-b", "--browser",
                        choices=["firefox", "chrome", "edge", "brave", "opera", "safari"],
                        default=None,
                        help="Browser to use for cookies (default: firefox)")
    parser.add_argument("--platforms", action="store_true", help="List all supported platforms")

    args = parser.parse_args()

    if args.platforms:
        print_banner()
        list_supported_platforms()
        sys.exit(0)

    if not args.url:
        parser.print_help()
        sys.exit(1)

    global DEBUG, VIDEO_QUALITY, BROWSER
    DEBUG = args.debug
    if args.browser:
        BROWSER = args.browser

    quality_map = {
        "best": "bestvideo+bestaudio/best",
        "4k": "bestvideo[height<=2160]+bestaudio/best[height<=2160]",
        "1080p": "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
        "720p": "bestvideo[height<=720]+bestaudio/best[height<=720]",
        "480p": "bestvideo[height<=480]+bestaudio/best[height<=480]",
        "360p": "bestvideo[height<=360]+bestaudio/best[height<=360]",
    }
    VIDEO_QUALITY = quality_map[args.quality]

    # Detect platform
    platform_key = detect_platform(args.url)
    if not platform_key:
        log("Could not detect platform from URL.", "ERR")
        log("Make sure the URL is from a supported platform:", "ERR")
        list_supported_platforms()
        sys.exit(1)

    print_banner(platform_key)
    log(f"Platform detected: {get_platform_name(platform_key)}", "OK")

    if not check_ffmpeg():
        log("ffmpeg not found in PATH!", "WARN")
        log("Video+audio merging and thumbnail embedding will not work.", "WARN")
        log("Install: https://ffmpeg.org/download.html (then add to PATH)", "WARN")
        print()

    if platform_needs_cookies(platform_key):
        log(f"This platform requires login. Make sure you're logged into {get_platform_name(platform_key)} in {BROWSER}.", "INFO")
    else:
        log(f"{get_platform_name(platform_key)} is free — no login required.", "OK")

    data = fetch_metadata(args.url, platform_key)
    if not data:
        sys.exit(1)

    output_dir = Path(args.output) if args.output else OUTPUT_DIR

    if is_movie(data, args.url, platform_key):
        log("Detected: Movie", "INFO")
        download_movie(args.url, output_dir, platform_key)
        sys.exit(0)

    if data.get("_type") != "playlist" or len(data.get("entries", [])) == 0:
        download_single_episode(args.url, output_dir, platform_key)
        sys.exit(0)

    title, episodes, seasons = parse_series(data, args.url, platform_key)

    if not episodes:
        log("No episodes found", "ERR")
        sys.exit(1)

    log(f"Found: {title} ({len(episodes)} episodes in {len(seasons)} seasons)", "OK")

    if args.list:
        list_episodes(title, seasons, platform_key)
        sys.exit(0)

    if not args.season and not args.all:
        log("Specify --season N or --all to download", "WARN")
        list_episodes(title, seasons, platform_key)
        sys.exit(1)

    to_download = filter_episodes(
        episodes,
        season=args.season if not args.all else None,
        ep_range=args.episodes,
    )

    if not to_download:
        log("No episodes match the filter", "ERR")
        sys.exit(1)

    series_dir = output_dir / safe_filename(title)
    series_dir.mkdir(parents=True, exist_ok=True)

    download_episodes(to_download, series_dir, platform_key)


if __name__ == "__main__":
    main()
