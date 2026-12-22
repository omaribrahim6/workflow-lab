import contextlib
import importlib.util
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "skills" / "ingest-video" / "scripts" / "ingest_video.py"
spec = importlib.util.spec_from_file_location("ingest_video", SCRIPT)
ingest_video = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ingest_video)

URL = "https://www.youtube.com/watch?v=abc123&list=PLdummy"


class TempDirCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name).resolve()


class Download(TempDirCase):
    def download_with_module(self, result):
        seen = {}
        out_dir = self.dir

        class FakeYDL:
            def __init__(self, opts):
                seen.update(opts)

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def extract_info(self, url, download):
                (out_dir / "source.mp4").write_bytes(b"x")
                return result

            def prepare_filename(self, info):
                return str(out_dir / "source.webm")

        out = io.StringIO()
        with mock.patch.dict(sys.modules, {"yt_dlp": types.SimpleNamespace(YoutubeDL=FakeYDL)}):
            with contextlib.redirect_stdout(out):
                video, info = ingest_video.download_video(URL, out_dir)
        self.assertEqual(video, out_dir / "source.mp4")
        return seen, info, out.getvalue()

    def test_module_downloads_one_video(self):
        opts, info, out = self.download_with_module({"title": "clip"})
        self.assertIs(opts["noplaylist"], True)
        self.assertEqual(opts["playlist_items"], "1")
        self.assertEqual((info["title"], out), ("clip", ""))

    def test_module_says_when_a_link_holds_more_videos(self):
        playlist = {"_type": "playlist", "title": "mix", "playlist_count": 50, "entries": [{"title": "first"}]}
        _, info, out = self.download_with_module(playlist)
        self.assertEqual(info["title"], "first")
        self.assertIn("50 videos", out)

    def test_cli_downloads_one_video(self):
        def fake_run(cmd, check):
            self.cmd = cmd
            (self.dir / "source.mp4").write_bytes(b"x")

        with mock.patch.dict(sys.modules, {"yt_dlp": None}), \
                mock.patch.object(ingest_video, "find_bin", return_value="yt-dlp"), \
                mock.patch.object(ingest_video.subprocess, "run", fake_run):
            ingest_video.download_video(URL, self.dir)
        self.assertIn("--no-playlist", self.cmd)
        self.assertEqual(self.cmd[self.cmd.index("--playlist-items") + 1], "1")


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe") and shutil.which("git"), "needs ffmpeg and git")
class LocalFileBundle(TempDirCase):
    def test_fallback_folder_keeps_media_and_home_paths_out_of_git(self):
        repo = self.dir / "repo"
        repo.mkdir()
        clip = self.dir / "clip.mp4"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=duration=1:size=64x64:rate=5", str(clip)], check=True
        )
        subprocess.run(
            [sys.executable, str(SCRIPT), str(clip), "--no-transcribe"], cwd=repo, check=True, capture_output=True
        )
        [bundle] = [p for p in (repo / "ingested-videos").iterdir() if p.is_dir()]
        meta = json.loads((bundle / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual((meta["source"], meta["video_file"], meta["frames_sheet"]), ("clip.mp4", "clip.mp4", "frames_sheet.jpg"))
        self.assertNotIn(str(self.dir), (bundle / "notes.md").read_text(encoding="utf-8"))

        (bundle / "source.mp4").write_bytes(b"x")
        listed = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard"], cwd=repo, check=True, capture_output=True, text=True
        ).stdout.split()
        names = {os.path.basename(p) for p in listed}
        self.assertEqual(names, {".gitignore", "meta.json", "notes.md", "transcript.txt", "frames_sheet.jpg"})


if __name__ == "__main__":
    unittest.main()
