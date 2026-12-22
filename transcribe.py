from pathlib import Path
import argparse,json,time,wave
import numpy as np
from faster_whisper import WhisperModel
root=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description='Transcribe a prepared 16 kHz mono WAV with a cached local model.')
parser.add_argument('--directory',type=Path,required=True)
parser.add_argument('--language',default='en')
parser.add_argument('--model',default='tiny.en')
args=parser.parse_args()
out=args.directory
start=time.monotonic()
print(f'Loading {args.model} on CPU with int8, two threads',flush=True)
model=WhisperModel(args.model,device='cpu',compute_type='int8',cpu_threads=2,num_workers=1,download_root=str(root/'models'),local_files_only=True)
with wave.open(str(out/'audio.wav'),'rb') as wav:
 assert wav.getnchannels()==1 and wav.getframerate()==16000 and wav.getsampwidth()==2
 audio=np.frombuffer(wav.readframes(wav.getnframes()),dtype=np.int16).astype(np.float32)/32768.0
segments,info=model.transcribe(audio,language=args.language,beam_size=3,condition_on_previous_text=False)
rows=[]
with (out/'transcript.txt').open('w') as f:
 for seg in segments:
  rows.append({'start':seg.start,'end':seg.end,'text':seg.text.strip()})
  f.write(f'[{seg.start:07.2f}–{seg.end:07.2f}] {seg.text.strip()}\n');f.flush()
  if len(rows)%25==0: print(f'Transcribed through {seg.end:.0f}s',flush=True)
(out/'transcript.json').write_text(json.dumps({'model':args.model,'language':info.language,'segments':rows,'elapsed_seconds':time.monotonic()-start},indent=2))
print(f'Done: {len(rows)} segments in {time.monotonic()-start:.1f}s',flush=True)
