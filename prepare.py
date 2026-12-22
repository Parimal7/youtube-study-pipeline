"""Prepare local evidence for a single YouTube video; does not write study notes."""
import argparse, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def run(*args):
    subprocess.run([str(a) for a in args], check=True)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('url')
    ap.add_argument('--height', type=int, default=720)
    ap.add_argument('--interval', type=int, default=30)
    ap.add_argument('--language', default='en')
    ap.add_argument('--no-asr', action='store_true')
    ap.add_argument('--resume', action='store_true', help='Reuse completed evidence for identical settings')
    args = ap.parse_args()
    if args.interval < 1 or args.height < 1:
        ap.error('height and interval must be positive')
    if not re.fullmatch(r'[A-Za-z0-9-]+', args.language):
        ap.error('language must be a language code such as en or es')
    import yt_dlp
    with yt_dlp.YoutubeDL({'quiet': True, 'noplaylist': True, 'skip_download': True, 'js_runtimes': {'node': {}}}) as ydl:
        info = ydl.extract_info(args.url, download=False)
    video_id = info['id']
    if not video_id.replace('-', '').replace('_', '').isalnum():
        raise ValueError('Unexpected video identifier')
    out = ROOT/'artifacts'/video_id
    out.mkdir(parents=True, exist_ok=True)
    marker = out / 'complete.json'
    captions = lambda: list(out.glob(f'{video_id}.{args.language}.vtt'))
    settings = {'height': args.height, 'interval': args.interval, 'language': args.language, 'no_asr': args.no_asr}
    if args.resume and marker.exists() and json.loads(marker.read_text()) == settings:
        sources = list(out.glob('*.info.json'))
        media_ready = any((out / f'{video_id}.{ext}').is_file() for ext in ('mp4', 'mkv', 'webm'))
        transcript_ready = args.no_asr or bool(captions()) or (out / 'transcript.json').is_file()
        if len(sources) == 1 and media_ready and transcript_ready and all(
            (out / name).is_file() for name in ('audio.wav', 'frame-manifest.json', 'preparation.json')
        ):
            print(f'Already prepared: {video_id}')
            return
    marker.unlink(missing_ok=True)
    # Download media independently of captions, so caption failures do not stop it.
    run(sys.executable, '-m', 'yt_dlp', '--ignore-config', '--no-playlist', '--js-runtimes', 'node',
        '--write-info-json', '-f', f'bestvideo[height<={args.height}]+bestaudio/best',
        '--merge-output-format', 'mp4', '-o', out/'%(id)s.%(ext)s', '--', args.url)
    caption = subprocess.run([sys.executable, '-m', 'yt_dlp', '--ignore-config', '--no-playlist',
        '--js-runtimes', 'node', '--skip-download', '--write-subs', '--write-auto-subs',
        '--sub-langs', args.language, '--sub-format', 'vtt', '-o', str(out/'%(id)s.%(ext)s'), '--', args.url])
    media = [p for p in out.glob(video_id+'.*') if p.suffix in {'.mp4', '.mkv', '.webm'} and '.f' not in p.stem]
    if len(media) != 1:
        raise RuntimeError(f'Expected one merged video, found {media}')
    video = media[0]
    run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', video,
        '-vn', '-ar', '16000', '-ac', '1', out/'audio.wav')
    frames = out/'frames'; frames.mkdir(exist_ok=True)
    for old_frame in frames.glob('sample-*.jpg'):
        old_frame.unlink()
    # Fixed interval with a timestamp manifest; inspect extra full frames as needed.
    run('ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', video,
        '-vf', f'fps=1/{args.interval},scale=1280:-1', frames/'sample-%05d.jpg')
    samples = sorted(frames.glob('sample-*.jpg'))
    (out/'frame-manifest.json').write_text(json.dumps([
        {'file':str(p.relative_to(out)), 'approx_seconds':args.interval*(i+0.5)}
        for i,p in enumerate(samples)], indent=2))
    captions_ok = caption.returncode == 0 and bool(captions())
    (out/'preparation.json').write_text(json.dumps({
        'source_url':args.url, 'video_id':video_id, 'title':info.get('title'),
        'duration':info.get('duration'), 'caption_download_succeeded':captions_ok,
        'frame_interval_seconds':args.interval,
        'limitation':'Sparse sampling can miss brief formulas or animations. Inspect targeted frames.'},indent=2))
    if not captions_ok and not args.no_asr:
        run(sys.executable, ROOT/'transcribe.py', '--directory', out, '--language', args.language,
            '--model', 'tiny.en' if args.language == 'en' else 'tiny')
    marker.write_text(json.dumps(settings))
    print(f'Evidence prepared in {out}; inspect it before synthesising notes.')

if __name__ == '__main__':
    main()
