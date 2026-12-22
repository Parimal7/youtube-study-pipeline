# YouTube Study Pipeline

Prepare timestamped study evidence from a YouTube video or playlist. The pipeline
uses yt-dlp for media and captions, FFmpeg for audio and frames, and local
faster-whisper transcription when captions aren't available. It was developed
while studying a 13-lecture TLA+ course. The scripts produce evidence files
for study or note-taking.

## Get the code

```sh
git clone https://github.com/Parimal7/youtube-study-pipeline.git
cd youtube-study-pipeline
```

## Setup on macOS

Install [Homebrew](https://brew.sh/) if needed. From the repository root:

```sh
brew install python@3.12 ffmpeg node
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m yt_dlp --version
ffmpeg -version
node --version
```

`yt-dlp` is the maintained downloader used here, so you don't need a separate
`youtube-dl` installation. The Python requirements include yt-dlp's default
extras for its YouTube JavaScript support. Node runs that code when required.

To enable English speech recognition, download the model once:

```sh
python -c 'from faster_whisper.utils import download_model; download_model("tiny.en", cache_dir="models")'
```

For another language, pre-cache `tiny` instead and pass an appropriate language
code to `prepare.py`. Transcription uses cached weights with a CPU-only setup.
No API key is required.

## Run

```sh
python prepare.py 'https://www.youtube.com/watch?v=VIDEO_ID'
python playlist.py 'https://www.youtube.com/playlist?list=PLAYLIST_ID'
```

Replace the placeholders with links you have permission to download. Add
`--no-asr` to either command for media and caption extraction without Whisper.
Run the same playlist command again to retry failures and skip completed work.
The playlist command reports per-video failures and exits nonzero if any fail.

Use `python prepare.py --help` to see the frame interval, height and language
options. To archive the original media, metadata and available transcript:

```sh
python archive.py artifacts/VIDEO_ID --archive-root ./archive --dry-run
python archive.py artifacts/VIDEO_ID --archive-root ./archive
```

Pass `--archive-root ./archive` to the playlist runner to archive each successful
video. Archive copies are checked with SHA-256 and existing different files are
preserved. Downloaded media, transcripts, frames, model weights and archives are
local generated files. Review the frame timestamps as approximate navigation
points and check important technical terms against the source.
