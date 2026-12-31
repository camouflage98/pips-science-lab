#!/usr/bin/env python3
"""Cut one long recording into lines and connect them to index.html.

  python3 tools/add_voice.py CHAPTER RECORDING.mp3 LINES.txt

CHAPTER    the chapter id, such as gravity, or shared for lines used everywhere
LINES.txt  one line per spoken paragraph, in recorded order, exactly as it appears in index.html.
           If the spoken words differ from the key, write:  key => spoken words
           Example:  quiz:magnet => Which of these sticks to a magnet? A cork, a paper clip, or a crayon?

Writes voice/CHAPTER-N.mp3 (a new number each time, so browsers never mix old and new files)
and updates CLIPS in index.html. Needs ffmpeg, and: pip install numpy pocketsphinx
"""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np
from pocketsphinx import Decoder, get_model_path

ROOT = Path(__file__).resolve().parent.parent
SR = 44100
NUM = {'0': 'zero', '1': 'one', '2': 'two', '3': 'three', '4': 'four', '5': 'five', '6': 'six', '7': 'seven', '8': 'eight',
       '9': 'nine', '10': 'ten', '11': 'eleven', '20': 'twenty', '30': 'thirty', '37': 'thirty seven', '40': 'forty', '55': 'fifty five', '1.5': 'one point five', '100': 'one hundred',
       '200': 'two hundred', '220': 'two hundred twenty'}
# Words missing from the speech dictionary, as CMU phonemes. Add more here when the script asks.
EXTRA = {'sliders': 'S L AY D ER Z', 'wobbles': 'W AA B AH L Z', 'loudness': 'L AW D N AH S', 'brr': 'B ER', 'pip': 'P IH P',
         'trilobite': 'T R AY L AH B AY T', 'gibbous': 'G IH B AH S', 'wheee': 'W IY', 'brrr': 'B ER', 'hnnng': 'HH AH NG',
         'pinwheel': 'P IH N W IY L', "moth's": 'M AO TH S', 'clothespin': 'K L OW Z P IH N', 'mmm': 'M',
         'copepod': 'K OW P AH P AA D', 'diatom': 'D AY AH T AA M',
         'skims': 'S K IH M Z', 'oof': 'UW F', 'beanbag': 'B IY N B AE G', 'eardrum': 'IH R D R AH M',
         'crumbly': 'K R AH M B L IY', 'fizzed': 'F IH Z D', 'fizzes': 'F IH Z IH Z', 'fizzing': 'F IH Z IH NG'}


def audio(path, rate, fmt):
    return subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-ac', '1', '-ar', str(rate), '-f', fmt, '-'],
                          capture_output=True, check=True).stdout


def words(text):
    out = []
    for w in text.replace('"', '').replace('’', "'").split():
        w = w.strip('.,?!:;')
        out += NUM.get(w, w).lower().split()
    return out


def align(path, spoken):
    """Start and end time of each line, by matching the known words to the audio."""
    per = [words(t) for t in spoken]
    flat = [w for p in per for w in p]
    known = {l.split()[0] for l in open(get_model_path('en-us/cmudict-en-us.dict')) if l.strip()}
    missing = sorted({w for w in flat if w not in known and w not in EXTRA})
    if missing:
        sys.exit(f'Add these words to EXTRA (or NUM for digits) in {Path(__file__).name}: {missing}')
    d = Decoder(samprate=16000, beam=1e-80, wbeam=1e-60, pbeam=1e-80, loglevel='FATAL', lm=None)
    for w in sorted(set(flat) - known):
        d.add_word(w, EXTRA[w], True)
    d.set_align_text(' '.join(flat))
    d.start_utt(); d.process_raw(audio(path, 16000, 's16le'), full_utt=True); d.end_utt()
    seg = [(re.sub(r'\(\d+\)$', '', s.word), s.start_frame / 100, (s.end_frame + 1) / 100) for s in d.seg()]
    seg = [s for s in seg if s[0][0] not in '<[']
    if [s[0] for s in seg] != flat:
        sys.exit('The recording does not match LINES.txt. Check the order and the wording.')
    out, i = [], 0
    for p in per:
        out.append((seg[i][1], seg[i + len(p) - 1][2])); i += len(p)
    return out


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    chapter, rec, listing = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    rows = [l.strip() for l in listing.read_text(encoding='utf-8').splitlines() if l.strip()]
    keys = [r.split(' => ')[0] for r in rows]
    spoken = [r.split(' => ')[-1] for r in rows]
    times = align(rec, spoken)
    a = np.frombuffer(audio(rec, SR, 'f32le'), np.float32)
    env = np.sqrt(np.convolve(a ** 2, np.ones(882) / 882, 'same'))

    def quietest(t0, t1):
        i0, i1 = int(max(t0 - .12, 0) * SR), int(min(t1 + .12, len(a) / SR) * SR)
        return i0 + int(np.argmin(env[i0:i1]))

    cuts = [0] + [quietest(times[i][1], times[i + 1][0]) for i in range(len(times) - 1)] + [len(a)]
    noise = max([float(env[c] / env.max()) for c in cuts[1:-1]] or [0])
    if noise > .02:
        sys.exit(f'A cut landed on speech (level {noise:.3f}). Record again with a clearer pause between lines.')
    out, clips, pos = [], {}, 0
    for i, key in enumerate(keys):
        s, e = cuts[i], cuts[i + 1]
        loud = np.where(env[s:e] > env.max() * .012)[0]
        g = a[max(s, s + loud[0] - 1300):min(e, s + loud[-1] + 3500)].copy()
        g[:300] *= np.linspace(0, 1, 300); g[-900:] *= np.linspace(1, 0, 900)
        g = np.clip(g * .1 / np.sqrt((g[np.abs(g) > .01] ** 2).mean()), -.97, .97)   # same loudness for every line
        clips[key] = [round(pos / SR, 3), round(len(g) / SR, 3)]
        gap = np.zeros(int(.15 * SR), np.float32)
        out += [g, gap]; pos += len(g) + len(gap)

    page = (ROOT / 'index.html').read_text(encoding='utf-8')
    found = re.search(r'const CLIPS=(\{.*\});', page)
    allclips = json.loads(found.group(1))
    n = max([int(f.rsplit('-', 1)[1]) for f in allclips if f.rsplit('-', 1)[0] == chapter] or [0]) + 1
    name = f'{chapter}-{n}'
    allclips[name] = clips
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-b:a', '72k',
                    str(ROOT / 'voice' / f'{name}.mp3')], input=np.concatenate(out).astype(np.float32).tobytes(), check=True)
    page = page[:found.start(1)] + json.dumps(allclips, separators=(',', ':')) + page[found.end(1):]
    (ROOT / 'index.html').write_text(page, encoding='utf-8')
    print(f'Wrote voice/{name}.mp3 with {len(keys)} lines and updated CLIPS.')


main()
