"""Archive source media, metadata and transcript without overwriting different files."""
import argparse, hashlib, json, re, shutil
from pathlib import Path

DEFAULT = Path(__file__).resolve().parent / 'archive'

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('directory',type=Path)
    ap.add_argument('--archive-root',type=Path,default=DEFAULT)
    ap.add_argument('--dry-run',action='store_true')
    args=ap.parse_args(); src=args.directory
    infos=list(src.glob('*.info.json'))
    if len(infos)!=1: raise ValueError('Expected exactly one video metadata file')
    info=json.loads(infos[0].read_text()); vid=info['id']
    if not re.fullmatch(r'[A-Za-z0-9_-]+',vid): raise ValueError('Invalid video ID')
    folder=args.archive_root/vid
    media=[p for p in src.iterdir() if p.suffix in {'.mp4','.mkv','.webm'} and '.f' not in p.stem]
    if len(media)!=1: raise ValueError('Expected exactly one merged source video')
    files=media+infos+sorted(src.glob('*.vtt'))+[p for p in [src/'transcript.txt',src/'transcript.json'] if p.exists()]
    manifest={'video_id':vid,'title':info.get('title'),'source_url':info.get('webpage_url'),
              'files':{p.name:digest(p) for p in files}}
    for p in files:
        dest=folder/p.name
        if dest.exists() and digest(dest)!=manifest['files'][p.name]:
            raise FileExistsError(f'Different archived file already exists: {dest}')
    if args.dry_run:
        print(json.dumps({'destination':str(folder),'files':[p.name for p in files]},indent=2));return
    folder.mkdir(parents=True,exist_ok=True)
    for p in files:
        dest=folder/p.name
        if not dest.exists():
            temp=folder/(p.name+'.partial')
            shutil.copyfile(p,temp)
            if digest(temp)!=manifest['files'][p.name]: raise RuntimeError('Copy verification failed')
            temp.rename(dest)
    # Verify also when reusing existing archived files.
    assert all(digest(folder/p.name)==manifest['files'][p.name] for p in files)
    (folder/'archive-manifest.json').write_text(json.dumps(manifest,indent=2))
    print(f'Archived and SHA-256 verified {len(files)} files in {folder}')

if __name__=='__main__':main()
