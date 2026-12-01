"""Make the voiceover for a promo script with Kokoro (offline TTS).

Writes one WAV per line plus timings.json: [{start, dur, words:[[word, t0, t1], ...]}, ...].
Word times are estimated from each word's share of the line's letters.
"""
import json, os, re, sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

TTS_DIR = os.environ.get("TTS_DIR", "/home/claude/tts")
GAP = 0.28  # pause between lines, seconds


def make(spec_path, out_dir):
    spec = json.load(open(spec_path))
    os.makedirs(out_dir, exist_ok=True)
    k = Kokoro(f"{TTS_DIR}/kokoro-v1.0.onnx", f"{TTS_DIR}/voices-v1.0.bin")
    t, out, parts, sr = 0.35, [], [], 24000
    for i, ln in enumerate(spec["lines"]):
        audio, sr = k.create(ln["say"], voice=spec.get("voice", "af_heart"), speed=spec.get("speed", 1.0), lang="en-us")
        # trim leading/trailing silence
        a = np.asarray(audio, dtype=np.float32)
        nz = np.where(np.abs(a) > 0.01)[0]
        a = a[max(0, nz[0] - 240): nz[-1] + 1200] if len(nz) else a
        dur = len(a) / sr
        words = ln.get("cap") or ln["say"]
        toks = words.split()
        weights = [max(1, len(re.sub(r"[^A-Za-z0-9]", "", w))) + 1.5 for w in toks]
        tot, acc, wt = sum(weights), 0.0, []
        for w, wg in zip(toks, weights):
            t0 = t + dur * acc / tot
            acc += wg
            wt.append([w, round(t0, 3), round(t + dur * acc / tot, 3)])
        out.append({"start": round(t, 3), "dur": round(dur, 3), "words": wt, "show": ln["show"], "cap": ln.get("cap", "")})
        parts.append((t, a))
        t += dur + GAP
    total = t + 1.6
    mix = np.zeros(int(total * sr) + sr, dtype=np.float32)
    for st, a in parts:
        i = int(st * sr)
        mix[i:i + len(a)] += a
    sf.write(f"{out_dir}/voice.wav", mix, sr)
    json.dump({"total": round(total, 2), "lines": out}, open(f"{out_dir}/timings.json", "w"), indent=1)
    print(f"voice: {total:.1f}s across {len(out)} lines")


if __name__ == "__main__":
    make(sys.argv[1], sys.argv[2])
