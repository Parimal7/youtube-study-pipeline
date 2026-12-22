"""Prepare each accessible video in a YouTube playlist and report failures."""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--no-asr", action="store_true")
    parser.add_argument("--archive-root", type=Path)
    args = parser.parse_args()

    result = subprocess.run(
        [sys.executable, "-m", "yt_dlp", "--ignore-config", "--flat-playlist",
         "--yes-playlist", "--js-runtimes", "node", "--print", "%(id)s", "--", args.url],
        capture_output=True, text=True,
    )
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="")
    video_ids = list(dict.fromkeys(
        line for line in result.stdout.splitlines() if re.fullmatch(r"[A-Za-z0-9_-]{11}", line)
    ))
    if not video_ids:
        parser.exit(1, "No YouTube video IDs returned. Check the playlist URL and yt-dlp output.\n")

    failed = []
    for index, video_id in enumerate(video_ids, 1):
        print(f"[{index}/{len(video_ids)}] {video_id}", flush=True)
        command = [sys.executable, str(ROOT / "prepare.py"), "--resume",
                   f"https://www.youtube.com/watch?v={video_id}"]
        if args.no_asr:
            command.append("--no-asr")
        status = subprocess.run(command).returncode
        if status == 0 and args.archive_root:
            status = subprocess.run(
                [sys.executable, str(ROOT / "archive.py"), str(ROOT / "artifacts" / video_id),
                 "--archive-root", str(args.archive_root)]
            ).returncode
        if status:
            failed.append(video_id)

    print(f"Prepared {len(video_ids) - len(failed)}/{len(video_ids)} videos.")
    if failed:
        print("Failed IDs: " + ", ".join(failed), file=sys.stderr)
    return int(bool(failed or result.returncode))


if __name__ == "__main__":
    raise SystemExit(main())
