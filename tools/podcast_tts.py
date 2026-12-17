#!/usr/bin/env python3
"""火车上的中文 - turns episode JSON (the transcripts-artifact format) into MP3 with Kokoro (offline, free).
Usage: python3 podcast_tts.py MODEL_DIR OUT_DIR <episode id>.json [...]   ->  OUT_DIR/<episode id>.mp3
Each episode json: {title, lessons..., lines:[{s:"#"|"晓"|"磊", t}]} (an ArtifactData out_dir export {data:{...}} also works).
The MP3 comment tag holds "T:" + the start second of every line (survives an ffmpeg re-encode).
Env: VOICE_XIAO (default 3, female 3-57), VOICE_LEI (default 60, male 58-102), SPEED (default 0.92), KBPS (default 48)."""
import sys, os, re, json, time, subprocess
import numpy as np, soundfile as sf, sherpa_onnx
md, out = sys.argv[1].rstrip('/') + '/', sys.argv[2]
os.makedirs(out, exist_ok=True)
VX, VL = int(os.environ.get('VOICE_XIAO', 3)), int(os.environ.get('VOICE_LEI', 60))
SPEED, KBPS = float(os.environ.get('SPEED', 0.92)), os.environ.get('KBPS', '48')
# 得 = děi ("must") in common spoken combinations; the stock lexicon reads 得 as neutral "de".
DEI = {'得先': 'ㄉ ㄟ 3 ㄒ 言 1', '可得': 'ㄎ ㄜ 3 ㄉ ㄟ 3', '就得': 'ㄐ 又 4 ㄉ ㄟ 3', '也得': 'ㄝ 3 ㄉ ㄟ 3',
       '还得': 'ㄏ ㄞ 2 ㄉ ㄟ 3', '都得': 'ㄉ ㄡ 1 ㄉ ㄟ 3'}
lex = open(md + 'lexicon-zh.txt', encoding='utf-8').read()
with open(md + 'lexicon-zh.txt', 'a', encoding='utf-8') as fh:
    for w, ph in DEI.items():
        if '\n' + w + ' ' not in lex: fh.write(w + ' ' + ph + '\n')
ud = open(md + 'dict/user.dict.utf8', encoding='utf-8').read()
with open(md + 'dict/user.dict.utf8', 'a', encoding='utf-8') as fh:
    for w in DEI:
        if '\n' + w + ' ' not in ud: fh.write(w + ' 10000 v\n')
cfg = sherpa_onnx.OfflineTtsConfig(
    model=sherpa_onnx.OfflineTtsModelConfig(
        kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(
            model=md + 'model.onnx', voices=md + 'voices.bin', tokens=md + 'tokens.txt',
            data_dir=md + 'espeak-ng-data', dict_dir=md + 'dict',
            lexicon=md + 'lexicon-us-en.txt,' + md + 'lexicon-zh.txt'),
        num_threads=os.cpu_count() or 2),
    rule_fsts=md + 'date-zh.fst,' + md + 'phone-zh.fst,' + md + 'number-zh.fst',
    max_num_sentences=1)
tts = sherpa_onnx.OfflineTts(cfg)

def clean(t):
    t = re.sub(r'[“”"「」《》『』]', '', t)
    t = re.sub(r'……+|…+', '，', t)
    t = re.sub(r'——+', '，', t)
    t = re.sub(r'[（(][^）)]*[）)]', '', t)
    t = re.sub(r'，\s*([，。！？])', r'\1', t)
    return t.strip('， ')

for f in sys.argv[3:]:
    ep = json.load(open(f, encoding='utf-8'))
    ep = ep.get('data', ep)
    name = os.path.splitext(os.path.basename(f))[0]  # input <episode id>.json -> output <episode id>.mp3
    t0, sr, parts = time.time(), 24000, []
    sil = lambda s: np.zeros(int(sr * s), dtype=np.float32)
    parts.append(sil(0.6))
    starts = []  # start time (s) of every line, stored in the MP3 comment so the player can jump to a line
    for ln in ep['lines']:
        starts.append(sum(len(x) for x in parts) / sr)
        if ln['s'] == '#':
            parts.append(sil(1.0)); continue
        txt = clean(ln['t'])
        if not txt: continue
        a = tts.generate(txt, sid=VX if ln['s'] == '晓' else VL, speed=SPEED)
        sr = a.sample_rate
        parts.append(np.asarray(a.samples, dtype=np.float32)); parts.append(sil(0.35))
    parts.append(sil(1.0))
    x = np.concatenate(parts)
    x = x / max(1e-6, np.abs(x).max()) * 0.89
    wav = os.path.join(out, name + '.wav'); mp3 = os.path.join(out, name + '.mp3')
    sf.write(wav, x, sr)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-ac', '1', '-b:a', KBPS + 'k',
                    '-metadata', 'title=' + ep.get('title', name), '-metadata', 'album=火车上的中文',
                    '-metadata', 'artist=林晓 & 王磊',
                    '-metadata', 'comment=T:' + ','.join('%.2f' % x for x in starts), mp3], check=True)
    os.remove(wav)
    print(json.dumps({'file': mp3, 'minutes': round(len(x) / sr / 60, 1), 'mb': round(os.path.getsize(mp3) / 1e6, 1),
                      'secs': round(time.time() - t0)}, ensure_ascii=False), flush=True)
