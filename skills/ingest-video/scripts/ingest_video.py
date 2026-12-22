#!/usr/bin/env python3
"""Ingest a social/tech video (TikTok, Instagram Reel, YouTube, X, or local file)
into a structured bundle for AI coding agents:

  <out>/
    meta.json          # title, creator, duration, description, links found in description
    transcript.txt     # cleaned captions/subtitles or local Whisper transcript
    frames/            # extracted keyframe JPEGs
    frames_sheet.jpg   # single contact sheet grid for quick vision-model reading
    notes.md           # starter audit note ready for the agent

Cross-platform (macOS, Linux, Windows). Requires yt-dlp (for URLs) and ffmpeg.
Optional: Pillow (timestamped labels on contact sheet) and whisperx / faster-whisper / whisper.
"""
import argparse
import datetime
import json
import math
import pathlib
import re
import shutil
import subprocess
import sys
import urllib.parse


FALLBACK_GITIGNORE = """\
*.mp4
*.mkv
*.webm
*.mov
*.m4a
*.mp3
*.wav
*.vtt
*.srt
*.info.json
frames/
"""


def find_bin(*names):
    for name in names:
        hit = shutil.which(name)
        if hit:
            return hit
    return None


def slugify(text, max_len=48):
    s = re.sub(r"[^a-zA-Z0-9]+", "-", (text or "").strip().lower()).strip("-")
    return (s[:max_len].strip("-") or "video")


def slug_from_source(source):
    p = pathlib.Path(source)
    if p.exists():
        return slugify(p.stem)
    m = re.search(r"/(?:reel|p|shorts|video|status)/([A-Za-z0-9_-]+)", source)
    if m:
        return slugify(m.group(1))
    parsed = urllib.parse.urlparse(source)
    qs = urllib.parse.parse_qs(parsed.query)
    if "v" in qs and qs["v"]:
        return slugify(qs["v"][0])
    tail = parsed.path.rstrip("/").split("/")[-1]
    return slugify(tail or parsed.netloc or "video")


def extract_urls(text):
    if not text:
        return []
    found = re.findall(r"https?://[^\s<>\"')]+", text)
    seen, out = set(), []
    for u in found:
        u = u.rstrip(".,;:!?")
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def probe_duration(video_path):
    ffprobe = find_bin("ffprobe", "ffprobe.exe")
    if not ffprobe:
        return None
    res = subprocess.run(
        [
            ffprobe, "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ],
        capture_output=True, text=True,
    )
    try:
        return float(res.stdout.strip())
    except ValueError:
        return None


def download_video(url, out_dir):
    """Download video + metadata + subtitles using yt_dlp Python module or yt-dlp CLI."""
    out_tmpl = str(out_dir / "source.%(ext)s")
    info = {}
    video_path = None

    try:
        import yt_dlp  # noqa: PLC0415

        opts = {
            "outtmpl": out_tmpl,
            "format": "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
            "merge_output_format": "mp4",
            "noplaylist": True,
            "playlist_items": "1",
            "allow_playlist_files": False,
            "writeinfojson": True,
            "writesubtitles": True,
            "writeautomaticsub": True,
            "subtitleslangs": ["en", "en-US", "en-GB", "en.*"],
            "subtitlesformat": "vtt/srt/best",
            "quiet": True,
            "no_warnings": True,
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True) or {}
            entries = [e for e in info.get("entries") or [] if e]
            if entries:
                if (info.get("playlist_count") or 0) > 1:
                    print(f"This link holds {info['playlist_count']} videos; ingesting only the first one.")
                info = entries[0]
            cand = pathlib.Path(ydl.prepare_filename(info)).with_suffix(".mp4")
            if cand.exists():
                video_path = cand
    except ImportError:
        exe = find_bin("yt-dlp", "yt-dlp.exe")
        if not exe:
            raise SystemExit(
                "yt-dlp is not installed.\n"
                "Install it with one of:\n"
                "  pip install yt-dlp\n"
                "  brew install yt-dlp          # macOS\n"
                "  winget install yt-dlp.yt-dlp # Windows"
            )
        cmd = [
            exe,
            "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
            "--merge-output-format", "mp4",
            "--no-playlist", "--playlist-items", "1", "--no-write-playlist-metafiles",
            "--write-info-json",
            "--write-subs", "--write-auto-subs",
            "--sub-langs", "en,en-US,en-GB,en.*",
            "--sub-format", "vtt/srt/best",
            "-o", out_tmpl,
            url,
        ]
        subprocess.run(cmd, check=True)
        info_files = sorted(out_dir.glob("source*.info.json"))
        if info_files:
            info = json.loads(info_files[0].read_text(encoding="utf-8"))

    if not video_path or not video_path.exists():
        matches = [
            p for p in sorted(out_dir.glob("source.*"))
            if p.suffix.lower() in {".mp4", ".mkv", ".webm", ".mov"}
        ]
        if not matches:
            raise RuntimeError(f"Download completed but no video file found in {out_dir}")
        video_path = matches[0]

    return video_path, info


def clean_subtitle_file(sub_path):
    """Parse VTT/SRT captions into deduplicated readable lines."""
    raw = sub_path.read_text(encoding="utf-8", errors="replace")
    lines = []
    prev = ""
    for line in raw.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")):
            continue
        if re.match(r"^\d+$", s):
            continue
        if "-->" in s:
            continue
        # Strip inline VTT tags like <00:01.200><c>word</c>
        s = re.sub(r"<[^>]+>", "", s)
        s = re.sub(r"\s+", " ", s).strip()
        if not s or s == prev:
            continue
        # Avoid incremental rolling captions repeating previous prefix
        if prev and s.startswith(prev):
            lines[-1] = s
        else:
            lines.append(s)
        prev = s
    return "\n".join(lines).strip()


def try_local_transcribe(video_path):
    """Best-effort local transcription via faster-whisper, whisperx, or whisper CLI."""
    # 1. faster-whisper Python package
    try:
        from faster_whisper import WhisperModel  # noqa: PLC0415

        model = WhisperModel("base.en", device="cpu", compute_type="int8")
        segments, _ = model.transcribe(str(video_path))
        out = [f"[{seg.start:6.1f}s] {seg.text.strip()}" for seg in segments if seg.text.strip()]
        if out:
            return "\n".join(out), "faster-whisper"
    except Exception:
        pass

    # 2. whisper CLI (openai-whisper)
    whisper_cli = find_bin("whisper", "whisper.exe")
    if whisper_cli:
        tmp_dir = video_path.parent / "_whisper_tmp"
        tmp_dir.mkdir(exist_ok=True)
        try:
            subprocess.run(
                [
                    whisper_cli, str(video_path),
                    "--model", "base.en",
                    "--output_format", "txt",
                    "--output_dir", str(tmp_dir),
                ],
                check=True, capture_output=True, text=True,
            )
            txt = tmp_dir / f"{video_path.stem}.txt"
            if txt.exists():
                return txt.read_text(encoding="utf-8", errors="replace").strip(), "whisper-cli"
        except Exception:
            pass
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    # 3. whisperx Python module
    try:
        import whisperx  # noqa: PLC0415

        model = whisperx.load_model("base.en", device="cpu", compute_type="int8")
        audio = whisperx.load_audio(str(video_path))
        result = model.transcribe(audio, batch_size=8)
        out = [
            f"[{seg['start']:6.1f}s] {seg['text'].strip()}"
            for seg in result.get("segments", [])
            if seg.get("text", "").strip()
        ]
        if out:
            return "\n".join(out), "whisperx"
    except Exception:
        pass

    return "", None


def extract_frames_and_sheet(video_path, out_dir, duration, interval, max_frames):
    ffmpeg = find_bin("ffmpeg", "ffmpeg.exe")
    if not ffmpeg:
        raise SystemExit(
            "ffmpeg is not installed.\n"
            "Install it with one of:\n"
            "  brew install ffmpeg          # macOS\n"
            "  sudo apt install ffmpeg      # Ubuntu/Debian\n"
            "  winget install Gyan.FFmpeg   # Windows"
        )

    frames_dir = out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    dur = duration or 30.0
    if interval is None:
        interval = 3.0 if dur <= 180 else 10.0
    # Ensure we do not exceed max_frames
    effective_interval = max(interval, dur / max(1, max_frames))

    timestamps = []
    t = 0.25 if dur > 0.5 else 0.0
    while t < dur and len(timestamps) < max_frames:
        timestamps.append(round(t, 2))
        t += effective_interval
    if not timestamps:
        timestamps = [0.0]

    extracted = []
    for idx, ts in enumerate(timestamps, start=1):
        dst = frames_dir / f"frame-{idx:02d}-{int(ts):04d}s.jpg"
        res = subprocess.run(
            [
                ffmpeg, "-y", "-v", "error",
                "-ss", f"{ts:.2f}",
                "-i", str(video_path),
                "-frames:v", "1",
                "-vf", "scale='min(480,iw)':-2",
                "-q:v", "4",
                str(dst),
            ],
            capture_output=True, text=True,
        )
        if res.returncode == 0 and dst.exists():
            extracted.append((ts, dst))

    sheet_path = out_dir / "frames_sheet.jpg"
    if not extracted:
        return extracted, None

    # Build a clean contact sheet: use Pillow if available (with timestamp badges), else ffmpeg tile filter
    try:
        from PIL import Image, ImageDraw  # noqa: PLC0415

        imgs = []
        for ts, p in extracted:
            im = Image.open(p).convert("RGB")
            imgs.append((ts, im))
        w, h = imgs[0][1].size
        cols = min(4, len(imgs))
        rows = math.ceil(len(imgs) / cols)
        pad = 8
        sheet = Image.new("RGB", (cols * (w + pad) + pad, rows * (h + pad) + pad), (18, 18, 22))
        draw = ImageDraw.Draw(sheet)
        for i, (ts, im) in enumerate(imgs):
            r, c = divmod(i, cols)
            x = pad + c * (w + pad)
            y = pad + r * (h + pad)
            if im.size != (w, h):
                im = im.resize((w, h))
            sheet.paste(im, (x, y))
            mins, secs = divmod(int(ts), 60)
            label = f" {mins:02d}:{secs:02d} "
            draw.rectangle([x + 6, y + 6, x + 76, y + 28], fill=(0, 0, 0))
            draw.text((x + 10, y + 10), label, fill=(255, 255, 255))
        sheet.save(sheet_path, quality=86)
        return extracted, sheet_path
    except Exception:
        # Stdlib fallback via ffmpeg concat + tile
        cols = min(4, len(extracted))
        rows = math.ceil(len(extracted) / cols)
        concat_file = frames_dir / "_list.txt"
        concat_file.write_text(
            "\n".join(f"file '{p.name}'" for _, p in extracted) + "\n",
            encoding="utf-8",
        )
        subprocess.run(
            [
                ffmpeg, "-y", "-v", "error",
                "-f", "concat", "-safe", "0", "-i", str(concat_file),
                "-vf", f"tile={cols}x{rows}:padding=6:margin=6:color=0x121216",
                "-frames:v", "1", "-q:v", "4",
                str(sheet_path),
            ],
            check=False,
        )
        concat_file.unlink(missing_ok=True)
        return extracted, (sheet_path if sheet_path.exists() else None)


def default_out_dir(slug):
    today = datetime.date.today().isoformat()
    cwd = pathlib.Path.cwd()
    if (cwd / "references").is_dir():
        return cwd / "references" / f"{today}-{slug}"
    root = cwd / "ingested-videos"
    root.mkdir(exist_ok=True)
    ignore = root / ".gitignore"
    if not ignore.exists():
        ignore.write_text(FALLBACK_GITIGNORE, encoding="utf-8")
    return root / f"{today}-{slug}"


def main():
    ap = argparse.ArgumentParser(description="Pull video metadata, transcript, and keyframe sheet for agent analysis.")
    ap.add_argument("source", help="Video URL (TikTok, IG Reel, YouTube, X) or path to a local video file")
    ap.add_argument("-o", "--out", help="Output directory (default: references/<date>-<slug> or ingested-videos/<date>-<slug>)")
    ap.add_argument("--interval", type=float, default=None, help="Seconds between extracted keyframes")
    ap.add_argument("--max-frames", type=int, default=24, help="Maximum keyframes to extract (default: 24)")
    ap.add_argument("--no-transcribe", action="store_true", help="Skip local Whisper fallback transcription")
    ap.add_argument("--delete-video", action="store_true", help="Remove downloaded video file after extracting frames & transcript")
    args = ap.parse_args()

    src_path = pathlib.Path(args.source)
    is_local = src_path.exists() and src_path.is_file()
    slug = slug_from_source(args.source)
    out_dir = pathlib.Path(args.out) if args.out else default_out_dir(slug)
    out_dir.mkdir(parents=True, exist_ok=True)

    info = {}
    if is_local:
        video_path = src_path.resolve()
        info = {"title": src_path.stem, "webpage_url": str(video_path)}
    else:
        print(f"Downloading {args.source} ...")
        video_path, info = download_video(args.source, out_dir)

    duration = info.get("duration") or probe_duration(video_path)

    # Transcript: prefer subtitles/captions, fallback to local Whisper
    transcript = ""
    transcript_source = None
    sub_candidates = sorted(
        list(out_dir.glob("*.vtt")) + list(out_dir.glob("*.srt")),
        key=lambda p: (".en." not in p.name.lower(), len(p.name)),
    )
    if sub_candidates:
        transcript = clean_subtitle_file(sub_candidates[0])
        if transcript:
            transcript_source = f"captions ({sub_candidates[0].name})"

    if not transcript and not args.no_transcribe:
        print("No captions found; trying local Whisper transcription ...")
        transcript, transcript_source = try_local_transcribe(video_path)

    transcript_path = out_dir / "transcript.txt"
    if transcript:
        transcript_path.write_text(transcript + "\n", encoding="utf-8")
    else:
        transcript_path.write_text(
            "(No captions available and no local Whisper engine installed. "
            "Install `faster-whisper` or `openai-whisper` for automatic audio transcription, "
            "or inspect frames_sheet.jpg + description links.)\n",
            encoding="utf-8",
        )

    print("Extracting keyframes and contact sheet ...")
    extracted, sheet_path = extract_frames_and_sheet(
        video_path, out_dir, duration, args.interval, args.max_frames
    )

    description = info.get("description") or ""
    links = extract_urls(description)
    meta = {
        "source": src_path.name if is_local else args.source,
        "title": info.get("title") or slug,
        "creator": info.get("uploader") or info.get("channel") or info.get("uploader_id"),
        "upload_date": info.get("upload_date"),
        "duration_sec": round(duration, 2) if isinstance(duration, (int, float)) else None,
        "description": description,
        "links_in_description": links,
        "transcript_source": transcript_source,
        "frames_count": len(extracted),
        "frames_sheet": sheet_path.name if sheet_path else None,
        "video_file": None if (args.delete_video and not is_local) else video_path.name,
    }
    meta_path = out_dir / "meta.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    notes_path = out_dir / "notes.md"
    if not notes_path.exists():
        links_md = "\n".join(f"- {u}" for u in links) if links else "- (none in description)"
        notes_path.write_text(
            f"# {meta['title']}\n\n"
            f"- **Source:** {meta['source']}\n"
            f"- **Creator:** {meta['creator'] or 'unknown'}\n"
            f"- **Duration:** {meta['duration_sec']}s\n"
            f"- **Transcript source:** {transcript_source or 'none'}\n"
            f"- **Contact sheet:** `{sheet_path.name if sheet_path else 'frames/'}`\n\n"
            f"## Links Found in Description\n{links_md}\n\n"
            f"## Real Mechanism (Agent Audit)\n- TBD\n\n"
            f"## Fit Against STACK.md & CONTEXT.md\n- TBD\n\n"
            f"## Verdict\n- [ ] Recommend & adapt\n- [ ] Skip\n",
            encoding="utf-8",
        )

    if args.delete_video and not is_local and video_path.exists():
        video_path.unlink()

    print(f"\nIngested bundle ready -> {out_dir}")
    print(f"  meta:       {meta_path}")
    print(f"  transcript: {transcript_path} ({transcript_source or 'missing'})")
    print(f"  frames:     {len(extracted)} keyframes -> {sheet_path or (out_dir / 'frames')}")
    print(f"  notes:      {notes_path}")


if __name__ == "__main__":
    main()
