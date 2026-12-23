"""Voice Actor: offline narration with a start and end time for every word."""
import re

import numpy as np
import yaml

from . import ROOT, config
from .episode import words

SR = 24000
MODEL = ROOT / "models" / "kokoro-v1.0.onnx"
TIMED = ROOT / "models" / "kokoro-timed.onnx"
VOICES = ROOT / "models" / "voices-v1.0.bin"
_k = None


def _add_timing_output():
    """The stock model computes phoneme lengths but hides them. Expose them."""
    import onnx
    from onnx import TensorProto, helper
    m = onnx.load(str(MODEL))
    m.graph.node.append(helper.make_node("Cast", ["/encoder/Clip_output_0"], ["duration"],
                                         to=TensorProto.INT64, name="yk_duration"))
    m.graph.output.append(helper.make_tensor_value_info("duration", TensorProto.INT64, None))
    onnx.save(m, str(TIMED))


def engine():
    global _k
    if _k is None:
        from kokoro_onnx import Kokoro
        if not MODEL.exists():
            raise SystemExit("Voice model missing. Run: python yk.py setup")
        if not TIMED.exists():
            _add_timing_output()
        _k = Kokoro(str(TIMED), str(VOICES))
    return _k


def _letters(ph):
    return sum(1 for c in ph if c.isalpha() or c in "ːˈˌ")


def _bare(ph):
    return ph.translate({ord(c): None for c in "ˈˌː"})


def phonemes(text):
    """Text to IPA, with our own pronunciations swapped in."""
    c, k = config()["voice"], engine()
    ph = k.tokenizer.phonemize(text, c["lang"])
    for name, ipa in (yaml.safe_load((ROOT / "data" / "pronounce.yaml").read_text(encoding="utf-8")) or {}).items():
        if name.lower() not in text.lower():
            continue
        # Stress marks move around in a sentence, so match without them.
        guess = _bare(k.tokenizer.phonemize(name, c["lang"])).strip()
        pat = r"[ˈˌː]*".join(re.escape(x) for x in guess)
        ph, n = re.subn(r"[ˈˌ]*" + pat + "ː?", ipa, ph)
        if not n:
            print(f"  note: could not apply the pronunciation of {name!r}")
    return ph


def speak(say):
    """-> (audio, [{w, s, e}]) for one beat."""
    c, k = config()["voice"], engine()
    toks = words(say)
    text = " ".join(t[1] for t in toks)
    audio, sr, timed = k.create_timed(phonemes(text), c["name"], speed=c["speed"], lang=c["lang"], is_phonemes=True,
                                      sentence_pause=0.22, clause_pause=0.06)
    assert sr == SR and timed, "voice model returned no word timings"
    marks = [t for t in timed if _letters(t.phoneme)]
    # Match words to phonemes by length. This survives numbers, contractions and
    # espeak gluing small words together, which counting spaces does not.
    size = [max(1, _letters(phonemes(t[1]))) for t in toks]
    edge = np.concatenate([[0], np.cumsum(size)]) / sum(size) * len(marks)
    out = []
    for i, (shown, _) in enumerate(toks):
        a = min(int(round(edge[i])), len(marks) - 1)
        b = min(max(int(round(edge[i + 1])) - 1, a), len(marks) - 1)
        out.append({"w": shown, "s": float(marks[a].start), "e": float(marks[b].end)})
    return np.asarray(audio, dtype=np.float32), out
