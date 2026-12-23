"""Audio Specialist: music and effects are synthesised here from scratch, so there
is no licence to track and nothing for a rights-matching system to claim."""
import subprocess

import numpy as np

SR = 48000
MOODS = {  # chord loops as semitones from the root, tempo, root MIDI note
    "wonder":  ([[0, 7, 11, 16], [-3, 4, 9, 12], [5, 9, 12, 19], [-5, 7, 11, 14]], 84, 50),
    "curious": ([[0, 7, 10, 15], [5, 8, 12, 19], [-2, 5, 10, 14], [3, 7, 10, 17]], 100, 48),
    "bright":  ([[0, 4, 7, 14], [-3, 4, 7, 12], [5, 9, 12, 16], [7, 11, 14, 17]], 106, 52),
}


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def _add(buf, at, x, gain=1.0):
    i = int(at * SR)
    if 0 <= i < len(buf):
        x = x[:len(buf) - i]
        buf[i:i + len(x)] += x * gain


def _pluck(f, dur=1.1):
    t = np.arange(int(dur * SR)) / SR
    x = sum(np.sin(2 * np.pi * f * n * t) * np.exp(-t * (4 + 3 * n)) / n for n in (1, 2, 3))
    return x * np.minimum(1, t / .004)


def _pad(f, dur):
    t = np.arange(int(dur * SR)) / SR
    x = sum(np.sin(2 * np.pi * f * d * t + d) for d in (1, 1.003, .997)) / 3
    x += .25 * np.sin(4 * np.pi * f * t)
    e = np.minimum(1, t / .5) * np.minimum(1, (dur - t) / .6)
    return x * np.clip(e, 0, 1)


def _kick():
    t = np.arange(int(.22 * SR)) / SR
    return np.sin(2 * np.pi * (48 * t + 2.6 * (1 - np.exp(-t * 34)))) * np.exp(-t * 17)


def music(dur, mood, seed):
    chords, bpm, root = MOODS[mood]
    r = np.random.default_rng(seed)
    root += int(r.integers(-2, 3))
    beat, buf = 60 / bpm, np.zeros(int(dur * SR) + SR)
    pattern = r.permutation([0, 2, 1, 3, 2, 1, 3, 0])   # each episode gets its own riff
    hat = r.standard_normal(int(.05 * SR)) * np.exp(-np.arange(int(.05 * SR)) / SR * 95)
    hat = np.diff(hat, prepend=0)
    bar = 0
    while bar * 4 * beat < dur:
        ch, t0 = chords[bar % 4], bar * 4 * beat
        for n in ch[:3]:
            _add(buf, t0, _pad(hz(root + n), 4 * beat + .5), .10)
        _add(buf, t0, _pad(hz(root + ch[0] - 12), 4 * beat + .3), .16)
        for i in range(8):
            if bar >= 1 and r.random() < .82:
                _add(buf, t0 + i * beat / 2, _pluck(hz(root + 12 + ch[pattern[i]])), .13)
            if bar >= 2:
                _add(buf, t0 + i * beat / 2, hat, .10 if i % 2 else .05)
        if bar >= 2:
            for i in (0, 2):
                _add(buf, t0 + i * beat, _kick(), .34)
        bar += 1
    buf = buf[:int(dur * SR)]
    fade = np.minimum(1, (dur - np.arange(len(buf)) / SR) / 1.2)
    return buf * np.clip(fade, 0, 1)


def effect(kind, i=0):
    if kind == "pop":
        t = np.arange(int(.09 * SR)) / SR
        f = [520, 620, 700, 780][i % 4]
        return np.sin(2 * np.pi * f * (1 + 1.4 * np.exp(-t * 60)) * t) * np.exp(-t * 48) * .5
    if kind == "swish":
        n = int(.34 * SR)
        x = np.random.default_rng(7).standard_normal(n)
        x = np.convolve(x, np.ones(14) / 14, "same")
        return x * np.sin(np.linspace(0, np.pi, n)) ** 2 * .55
    if kind == "close":   # the ring snapping shut
        out = np.zeros(int(1.7 * SR))
        for j, m in enumerate((76, 81, 88)):
            _add(out, j * .075, _pluck(hz(m), 1.5), .38)
        _add(out, 0, _kick(), .7)
        return out
    raise KeyError(kind)


def duck(voice, floor=.42):
    """Envelope that lowers the music while someone is speaking."""
    hop = SR // 100
    env = np.array([np.sqrt(np.mean(voice[i:i + hop] ** 2)) for i in range(0, len(voice), hop)])
    on, g, out = env > .012, 1.0, []
    for v in on:
        g += ((floor if v else 1.0) - g) * (.25 if v else .035)
        out.append(g)
    return np.repeat(out, hop)[:len(voice)]


def mix(voice24, cues, dur, mood, seed, music_db, lufs, path):
    import soundfile as sf
    n = int(dur * SR)
    src = np.arange(len(voice24)) / 24000
    voice = np.interp(np.arange(n) / SR, src, voice24, right=0)
    voice = voice / (np.max(np.abs(voice)) + 1e-9) * .8
    speech = np.sqrt(np.mean(voice[np.abs(voice) > .01] ** 2))
    m = music(dur, mood, seed)
    m *= speech * 10 ** (music_db / 20) / (np.sqrt(np.mean(m ** 2)) + 1e-9) / .42
    fx = np.zeros(n)
    for i, (at, kind) in enumerate(cues):
        _add(fx, at, effect(kind, i), {"pop": .16, "swish": .2, "close": .5}[kind])
    out = voice + m * duck(voice) + fx
    raw = str(path) + ".raw.wav"
    sf.write(raw, np.clip(out / max(1, np.max(np.abs(out))) * .95, -1, 1), SR)
    # Two-pass loudness so every video plays at the same volume.
    import json
    import os
    import re
    f = f"loudnorm=I={lufs}:TP=-1.5:LRA=11"
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", f + ":print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    j = json.loads(re.search(r"\{[^{}]+\}\s*$", log).group(0))
    f += (f":measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", f, "-ar", str(SR), "-ac", "2", str(path)], check=True)
    os.unlink(raw)
