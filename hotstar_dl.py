#!/usr/bin/env python3
"""
📦 OttBox — Your multi-platform OTT downloader
================================================
Download TV series and movies from OTT platforms with max quality,
proper naming (S01E01 format), and embedded thumbnails.

Usage:
    python hotstar_dl.py <URL> --list           # List all episodes
    python hotstar_dl.py <URL> --season 1       # Download season 1
    python hotstar_dl.py <URL> --all            # Download all seasons
    python hotstar_dl.py <MOVIE_URL>            # Download a movie

Requirements:
    - Python 3.8+
    - yt-dlp (pip install yt-dlp)
    - ffmpeg in PATH
    - Browser with OTT platform login

Author: https://github.com/YOUR_USERNAME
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
from typing import List, Dict, Optional

# ============================================================================
# CONFIGURATION - Edit these to customize
# ============================================================================

# Default output directory (will create subfolders for each series)
OUTPUT_DIR = Path.home() / "Downloads" / "Hotstar"

# Video quality: "bestvideo+bestaudio/best" for max quality
VIDEO_QUALITY = "bestvideo+bestaudio/best"

# Browser to use for cookies (firefox, chrome, edge, etc.)
BROWSER = "firefox"

# Enable debug output
DEBUG = False

# ============================================================================
# ANSI COLORS FOR PRETTY OUTPUT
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
    """Colored log output."""
    colors = {
        "INFO": Color.CYAN, 
        "OK": Color.GREEN, 
        "WARN": Color.YELLOW, 
        "ERR": Color.RED, 
        "DBG": Color.DIM
    }
    if level == "DBG" and not DEBUG:
        return
    c = colors.get(level, Color.RESET)
    print(f"{c}[{level}]{Color.RESET} {msg}")

def check_ffmpeg() -> bool:
    """Check if ffmpeg is available in PATH."""
    try:
        subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True, timeout=10
        )
        return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def print_banner():
    """Print app banner."""
    print(f"""
{Color.MAGENTA}{Color.BOLD}╔══════════════════════════════════════════════════════════╗
║  📦  OttBox — Your multi-platform OTT downloader         ║
║      Max Quality • Auto Thumbnails • Smart Naming          ║
╚══════════════════════════════════════════════════════════╝{Color.RESET}
""")

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def safe_filename(s: str) -> str:
    """Remove invalid characters from filename."""
    for c in r'<>:"/\|?*':
        s = s.replace(c, '')
    return re.sub(r'\s+', ' ', s).strip()[:180]


def run_ytdlp(args: List[str], show_progress: bool = True) -> bool:
    """Run yt-dlp with live progress output."""
    cmd = [sys.executable, "-m", "yt_dlp"] + args
    
    log(f"Running yt-dlp...", "DBG")
    
    try:
        process = subprocess.Popen(
            cmd, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        
        for line in process.stdout:
            line = line.strip()
            if line:
                if '[download]' in line and '%' in line and show_progress:
                    # Show download progress on same line
                    print(f"\r   {Color.BLUE}{line[:75]}{Color.RESET}", end="", flush=True)
                elif 'ERROR' in line:
                    print(f"\n   {Color.RED}{line}{Color.RESET}")
                elif DEBUG and ('Merging' in line or 'Destination' in line):
                    print(f"\n   {Color.DIM}{line[:70]}{Color.RESET}")
        
        process.wait(timeout=60)
        print()  # Newline after progress
        return process.returncode == 0
        
    except Exception as e:
        log(f"yt-dlp error: {e}", "ERR")
        return False


def find_video_file(output_dir: Path, base_name: str) -> Optional[Path]:
    """Find downloaded video file (handles temp file renaming and unmerged streams)."""
    # Direct match
    mp4 = output_dir / f"{base_name}.mp4"
    if mp4.exists():
        return mp4
    
    # Wait for temp files to be released (Windows antivirus)
    time.sleep(5)
    
    # Search for variations
    video_file = None
    audio_file = None
    
    for f in output_dir.iterdir():
        if not f.is_file():
            continue
        if base_name not in f.name:
            continue
        
        # Found the merged file
        if f.suffix.lower() == '.mp4' and '.f' not in f.name.lower():
            return f
        
        # Detect unmerged video stream (e.g., .f302.mp4, .f614.mp4)
        if re.search(r'\.f\d+\.mp4$', f.name, re.IGNORECASE):
            video_file = f
        # Detect unmerged audio stream (e.g., .f140.m4a, .m4a)
        elif f.suffix.lower() in ['.m4a', '.aac', '.opus', '.webm']:
            audio_file = f
        elif re.search(r'\.f\d+\.m4a$', f.name, re.IGNORECASE):
            audio_file = f
        
        # Handle temp files
        if '.temp' in f.name.lower() and f.stat().st_size > 10_000_000:
            target = output_dir / f"{base_name}.mp4"
            for _ in range(30):
                try:
                    f.rename(target)
                    return target
                except:
                    time.sleep(1)
    
    # If we found unmerged streams, try to merge them manually
    if video_file and audio_file:
        log("Found unmerged video + audio streams, attempting manual merge...", "WARN")
        merged = manual_merge(video_file, audio_file, output_dir / f"{base_name}.mp4")
        if merged:
            return merged
    elif video_file and not audio_file:
        # Video-only, just rename it
        target = output_dir / f"{base_name}.mp4"
        try:
            video_file.rename(target)
            return target
        except:
            return video_file
    
    return None


def manual_merge(video: Path, audio: Path, output: Path) -> Optional[Path]:
    """Manually merge video and audio streams using ffmpeg."""
    if not check_ffmpeg():
        log("ffmpeg not found! Cannot merge video + audio.", "ERR")
        log("Install ffmpeg: https://ffmpeg.org/download.html", "ERR")
        log(f"Your files are saved separately:", "WARN")
        log(f"  Video: {video.name}", "WARN")
        log(f"  Audio: {audio.name}", "WARN")
        return None
    
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video),
        "-i", str(audio),
        "-c", "copy",
        str(output)
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=300)
        if result.returncode == 0 and output.exists():
            log("Merge successful!", "OK")
            # Clean up separate streams
            for _ in range(10):
                try:
                    video.unlink()
                    audio.unlink()
                    break
                except:
                    time.sleep(1)
            return output
        else:
            log(f"Merge failed: {result.stderr.decode(errors='replace')[:100]}", "ERR")
    except Exception as e:
        log(f"Merge error: {e}", "ERR")
    
    return None


def find_thumbnail(output_dir: Path, base_name: str) -> Optional[Path]:
    """Find thumbnail file for embedding."""
    # Extract episode label for matching
    m = re.search(r'(S\d{2}E\d{2,3})', base_name, re.IGNORECASE)
    ep_label = m.group(1).upper() if m else base_name
    
    # Check exact match first
    for ext in ['.jpg', '.jpeg', '.png', '.webp']:
        thumb = output_dir / f"{base_name}{ext}"
        if thumb.exists():
            return thumb
    
    # Search by episode label
    for f in output_dir.iterdir():
        if f.is_file() and f.suffix.lower() in ['.jpg', '.jpeg', '.png', '.webp']:
            if f.name.upper().startswith(ep_label) or base_name in f.name:
                return f
    
    return None


def embed_thumbnail(video: Path, thumb: Path) -> bool:
    """Embed thumbnail into video using ffmpeg."""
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
        str(tmp_out)
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=120)
        
        if result.returncode != 0:
            log("ffmpeg failed", "WARN")
            return False
        
        # Rename with retries (Windows file locking)
        for _ in range(20):
            try:
                video.rename(backup)
                tmp_out.rename(video)
                backup.unlink(missing_ok=True)
                thumb.unlink(missing_ok=True)
                log("Thumbnail embedded!", "OK")
                return True
            except:
                time.sleep(1)
        
        return False
        
    except Exception as e:
        log(f"Embed error: {e}", "ERR")
        # Cleanup
        if tmp_out.exists():
            try: tmp_out.unlink()
            except: pass
        if backup.exists() and not video.exists():
            try: backup.rename(video)
            except: pass
        return False


def cleanup_temp_files(output_dir: Path, base_name: str):
    """Remove leftover temp files (.faudio, .fvideo, etc.)."""
    temp_markers = ['.faudio', '.fvideo', '.temp', '.part', '.f4', '.f5']
    for f in output_dir.iterdir():
        if f.is_file() and base_name in f.name:
            if any(m in f.name.lower() for m in temp_markers):
                try:
                    f.unlink()
                except:
                    pass


# ============================================================================
# CONTENT FUNCTIONS
# ============================================================================

def fetch_metadata(url: str) -> Dict:
    """Fetch content metadata from the OTT platform."""
    log("Fetching metadata...", "INFO")
    
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--cookies-from-browser", BROWSER,
        "--flat-playlist", "-J", url
    ]
    
    try:
        r = subprocess.run(
            cmd, capture_output=True, text=True,
            timeout=120, encoding='utf-8', errors='replace'
        )
        if r.returncode == 0:
            return json.loads(r.stdout)
        else:
            log(f"Fetch failed: {r.stderr[:100]}", "ERR")
    except Exception as e:
        log(f"Fetch error: {e}", "ERR")
    return {}


def is_movie(data: Dict, url: str) -> bool:
    """Check if the content is a movie (single video, not a series episode)."""
    if data.get("_type") == "playlist" and len(data.get("entries", [])) > 0:
        return False
    # A URL with /shows/ is a series episode, not a movie
    if "/shows/" in url or "/tv/" in url:
        return False
    return True


def parse_series(data: Dict, url: str) -> tuple:
    """Parse series metadata into episodes and seasons."""
    entries = data.get("entries", [])
    episodes = []
    seasons = {}
    
    # Check if entries have season/episode numbers
    has_numbering = any(
        e.get("season_number") and e.get("episode_number")
        for e in entries[:5]
    )
    
    for i, e in enumerate(entries):
        ep_url = e.get("url") or ""
        ep_id = e.get("id") or ""
        
        # Extract ID from URL if not present
        if not ep_id and ep_url:
            m = re.search(r'/(\d{7,})(?:/|$|\?)', ep_url)
            if m:
                ep_id = m.group(1)
        
        # Build full URL
        if ep_url and not ep_url.startswith('http'):
            ep_url = f"https://www.hotstar.com{ep_url}"
        
        season_num = e.get("season_number")
        episode_num = e.get("episode_number")
        
        # If numbering is missing, try to infer from season grouping
        if not season_num:
            season_num = e.get("season") or 1
        if not episode_num:
            episode_num = i + 1
        
        ep = {
            "id": ep_id,
            "title": safe_filename(e.get("title", f"Episode {i+1}")),
            "url": ep_url,
            "season": int(season_num),
            "episode": int(episode_num),
        }
        episodes.append(ep)
        
        s = ep["season"]
        if s not in seasons:
            seasons[s] = []
        seasons[s].append(ep)
    
    # Re-number episodes per season if all episodes were assigned sequential global numbers
    if not has_numbering:
        for s_num, s_eps in seasons.items():
            for idx, ep in enumerate(s_eps):
                ep["episode"] = idx + 1
    
    # Get series title
    title = data.get("title") or data.get("series") or "Unknown"
    if title == "Unknown":
        m = re.search(r'/shows?/([^/]+)/', url)
        if m:
            title = safe_filename(m.group(1).replace('-', ' ').title())
    
    return title, episodes, seasons


def fetch_episode_details(url: str) -> Dict:
    """Fetch full metadata for a single episode (not flat-playlist)."""
    log("Fetching episode details...", "DBG")
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--cookies-from-browser", BROWSER,
        "--skip-download", "--print-json", url
    ]
    try:
        r = subprocess.run(
            cmd, capture_output=True, text=True,
            timeout=120, encoding='utf-8', errors='replace'
        )
        if r.returncode == 0:
            return json.loads(r.stdout)
    except Exception:
        pass
    return {}


def extract_episode_info(url: str, data: Dict) -> Dict:
    """Extract season/episode numbers from URL patterns or metadata."""
    info = {
        "season": data.get("season_number"),
        "episode": data.get("episode_number"),
        "series": data.get("series"),
        "title": data.get("title") or data.get("episode") or "",
    }
    
    # Try to get from full metadata if flat-playlist didn't have it
    if not info["season"] or not info["episode"]:
        details = fetch_episode_details(url)
        if details:
            info["season"] = info["season"] or details.get("season_number")
            info["episode"] = info["episode"] or details.get("episode_number")
            info["series"] = info["series"] or details.get("series")
            info["title"] = info["title"] or details.get("title") or ""
    
    # Fallback: try extracting from URL pattern
    if not info["season"]:
        m = re.search(r'[/\-]s(?:eason)?[_\-]?(\d+)', url, re.IGNORECASE)
        info["season"] = int(m.group(1)) if m else 1
    
    if not info["episode"]:
        m = re.search(r'[/\-]e(?:pisode)?[_\-]?(\d+)', url, re.IGNORECASE)
        if m:
            info["episode"] = int(m.group(1))
    
    # Extract series name from URL
    if not info["series"]:
        m = re.search(r'/shows?/([^/]+)/', url)
        if m:
            info["series"] = m.group(1).replace('-', ' ').title()
    
    return info


def download_single_episode(url: str, output_dir: Path) -> bool:
    """Download a single episode URL with proper S##E## naming."""
    log("Detected: Series episode", "INFO")
    log("Fetching episode info for proper naming...", "INFO")
    
    data = fetch_metadata(url)
    info = extract_episode_info(url, data)
    
    series_name = safe_filename(info.get("series") or "Unknown Series")
    ep_title = safe_filename(info.get("title") or "Episode")
    season = info.get("season") or 1
    episode = info.get("episode")
    
    # Build filename
    if episode:
        base_name = f"S{season:02d}E{episode:02d} {ep_title}"
    else:
        base_name = f"S{season:02d} {ep_title}"
    
    # Create series subfolder
    series_dir = output_dir / series_name
    series_dir.mkdir(parents=True, exist_ok=True)
    
    output_path = series_dir / f"{base_name}.mp4"
    if output_path.exists():
        log("Already downloaded, skipping", "WARN")
        return True
    
    log(f"Saving as: {base_name}.mp4", "INFO")
    log(f"Folder: {series_dir}", "INFO")
    
    args = [
        "--cookies-from-browser", BROWSER,
        "-f", VIDEO_QUALITY,
        "--merge-output-format", "mp4",
        "-o", str(series_dir / f"{base_name}.%(ext)s"),
        "--no-part",
        "--file-access-retries", "50",
        "--retries", "20",
        "--write-thumbnail",
        "--convert-thumbnails", "jpg",
        url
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


def list_episodes(title: str, seasons: Dict):
    """Display available episodes."""
    print(f"\n{Color.BOLD}{Color.MAGENTA}📺 {title}{Color.RESET}\n")
    
    total = sum(len(eps) for eps in seasons.values())
    print(f"   {total} episodes in {len(seasons)} season(s)\n")
    
    for season in sorted(seasons.keys()):
        eps = seasons[season]
        print(f"{Color.YELLOW}Season {season}{Color.RESET} ({len(eps)} episodes)")
        for ep in eps[:5]:
            print(f"   S{ep['season']:02d}E{ep['episode']:02d}  {ep['title'][:45]}")
        if len(eps) > 5:
            print(f"   ... and {len(eps)-5} more")
        print()


def filter_episodes(episodes: List[Dict], season: Optional[int], ep_range: Optional[str]) -> List[Dict]:
    """Filter episodes by season and range."""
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


def download_movie(url: str, output_dir: Path) -> bool:
    """Download a single movie."""
    log("Downloading movie...", "INFO")
    
    # Get movie title
    data = fetch_metadata(url)
    title = safe_filename(data.get("title", "Movie"))
    
    output_path = output_dir / f"{title}.mp4"
    if output_path.exists():
        log("Already downloaded, skipping", "WARN")
        return True
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    args = [
        "--cookies-from-browser", BROWSER,
        "-f", VIDEO_QUALITY,
        "--merge-output-format", "mp4",
        "-o", str(output_dir / f"{title}.%(ext)s"),
        "--no-part",
        "--file-access-retries", "50",
        "--write-thumbnail",
        "--convert-thumbnails", "jpg",
        url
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


def download_episodes(episodes: List[Dict], output_dir: Path):
    """Download multiple episodes."""
    total = len(episodes)
    ok, fail = 0, 0
    
    print(f"\n{Color.BOLD}📥 Downloading {total} episode(s){Color.RESET}")
    print(f"   {Color.CYAN}{output_dir}{Color.RESET}\n")
    print("=" * 60)
    
    for i, ep in enumerate(episodes):
        base_name = f"S{ep['season']:02d}E{ep['episode']:02d} {ep['title']}"
        output_path = output_dir / f"{base_name}.mp4"
        
        print(f"\n{Color.BOLD}[{i+1}/{total}] {base_name}{Color.RESET}")
        
        if output_path.exists():
            log("Already exists, skipping", "WARN")
            ok += 1
            continue
        
        video_url = ep.get('url') or f"https://www.hotstar.com/in/tv/{ep['id']}"
        
        args = [
            "--cookies-from-browser", BROWSER,
            "-f", VIDEO_QUALITY,
            "--merge-output-format", "mp4",
            "-o", str(output_dir / f"{base_name}.%(ext)s"),
            "--no-part",
            "--file-access-retries", "50",
            "--retries", "20",
            "--write-thumbnail",
            "--convert-thumbnails", "jpg",
            video_url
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
    
    # Summary
    print("\n" + "=" * 60)
    print(f"\n{Color.BOLD}📊 SUMMARY{Color.RESET}")
    print(f"   {Color.GREEN}✅ Downloaded: {ok}{Color.RESET}")
    if fail:
        print(f"   {Color.RED}❌ Failed: {fail}{Color.RESET}")
    print(f"   {Color.CYAN}📁 Location: {output_dir}{Color.RESET}\n")


# ============================================================================
# MAIN
# ============================================================================

def main():
    # Enable ANSI colors on Windows
    os.system("")
    
    parser = argparse.ArgumentParser(
        description="📦 OttBox — Download series and movies from OTT platforms",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s "URL" --list           List all episodes
  %(prog)s "URL" --season 1       Download season 1
  %(prog)s "URL" -s 2 -e 1-10     Download episodes 1-10 of season 2
  %(prog)s "URL" --all            Download all seasons
  %(prog)s "MOVIE_URL"            Download a movie
        """
    )
    
    parser.add_argument("url", help="OTT platform URL (series or movie)")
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
    
    args = parser.parse_args()
    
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
    
    print_banner()
    
    # Check for ffmpeg
    if not check_ffmpeg():
        log("ffmpeg not found in PATH!", "WARN")
        log("Video+audio merging and thumbnail embedding will not work.", "WARN")
        log("Install: https://ffmpeg.org/download.html (then add to PATH)", "WARN")
        print()
    
    # Fetch metadata
    data = fetch_metadata(args.url)
    if not data:
        sys.exit(1)
    
    # Determine output directory
    output_dir = Path(args.output) if args.output else OUTPUT_DIR
    
    # Check if it's a movie or series
    if is_movie(data, args.url):
        log("Detected: Movie", "INFO")
        download_movie(args.url, output_dir)
        sys.exit(0)
    
    # Single episode URL (not a playlist, but from a series)
    if data.get("_type") != "playlist" or len(data.get("entries", [])) == 0:
        download_single_episode(args.url, output_dir)
        sys.exit(0)
    
    # It's a series playlist
    title, episodes, seasons = parse_series(data, args.url)
    
    if not episodes:
        log("No episodes found", "ERR")
        sys.exit(1)
    
    log(f"Found: {title} ({len(episodes)} episodes in {len(seasons)} seasons)", "OK")
    
    # List mode
    if args.list:
        list_episodes(title, seasons)
        sys.exit(0)
    
    # Validate arguments
    if not args.season and not args.all:
        log("Specify --season N or --all to download", "WARN")
        list_episodes(title, seasons)
        sys.exit(1)
    
    # Filter episodes
    to_download = filter_episodes(
        episodes,
        season=args.season if not args.all else None,
        ep_range=args.episodes
    )
    
    if not to_download:
        log("No episodes match the filter", "ERR")
        sys.exit(1)
    
    # Create output directory
    series_dir = output_dir / safe_filename(title)
    series_dir.mkdir(parents=True, exist_ok=True)
    
    # Download
    download_episodes(to_download, series_dir)


if __name__ == "__main__":
    main()
