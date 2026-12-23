"""The voices of the book: one designed voice for each person, none copied from anybody. Model: openbmb/VoxCPM2 (Apache 2.0).

  python cast.py design <folder> <lang> [take ...]     a short sample of every voice: <folder>/<lang>/<who>_<take>.wav
  python cast.py read <folder> <lang> <page,page,...>  the lines of heard.json, each in its own voice: <folder>/<lang>/lines/<page>_<nn>.wav
Reading uses <folder>/<lang>/<who>.wav, the take that was chosen. Needs voxcpm 2, torch 2.9.
"""
import difflib, json, re, sys, time
from pathlib import Path

HEARD = Path(__file__).resolve().parent.parent / "runs/pipe-unpaid-loaf-2/book/heard.json"
CAST = {  # who: (the voice, sample in Vietnamese, sample in English)
    "narrator": ("A man of about sixty, deep, warm, slightly husky voice with a smile in it; a master storyteller telling a winter tale by the fire, lively and expressive, never monotonous",
                 "Ngày xưa, bên kia cánh đồng cuối làng, có một bức tường bằng tuyết. Và đêm nay, tôi sẽ kể cho các bạn nghe chuyện về bức tường ấy.",
                 "Once, beyond the last field of the village, there stood a wall of snow. And tonight I shall tell you the tale of that wall."),
    "corin": ("A young man of twenty-five, clear, soft, light tenor voice; earnest, shy and gentle",
              "Tôi từ bên kia bức tường sang đây. Tôi chưa từng đi qua đó bao giờ, và tôi không biết phải trả bao nhiêu.",
              "I come from the other side of the wall. I never came through it before, and I do not know what I must pay."),
    "maud": ("A young woman of twenty-five, warm, bright, merry voice; lively, down to earth, quick to laugh",
             "Bánh vừa ra lò đấy, còn nóng hổi. Anh ăn đi, kẻo nguội mất, rồi hãy kể chuyện cho tôi nghe.",
             "It is just out of the oven, and still hot. Eat it before it grows cold, and then tell me your story."),
    "sunnifa": ("A woman of thirty-five, low, cool, stately contralto voice; calm, severe and measured",
                "Mỗi thứ cho đi đều phải có một thứ trả lại. Chị giữ sợi dây này, và chị đếm từng cái nút một.",
                "For each thing given there must be a thing returned. I keep this cord, and I count the knots one by one."),
    "tibb": ("An old man of nearly eighty, thin, cracked, raspy country voice; sly, teasing, chuckling",
             "Lão già này đứng ở hàng rào năm mươi năm rồi, cô ạ. Chưa ai mặc cả được với lão đâu, hề hề.",
             "Fifty years I have stood at this hedge, my girl. And nobody ever got the better of old Tibb, heh heh."),
    "girl": ("A little girl of six, small, high, clear, curious voice",
             "Cái bánh này thơm quá. Cháu chưa thấy cái bánh nào tròn như thế này bao giờ.",
             "This bun smells so good. I never saw a bun as round as this one."),
    "boy": ("A little boy of eight, bright, blunt, cheeky voice",
            "Cháu ăn ba cái rồi mà vẫn còn đói. Sao chú kia lại không ăn gì ạ?",
            "I ate three of them, and I am hungry still. Why does that man eat nothing?"),
}


def words(t):
    return re.sub(r"[^\w ]", " ", t.lower()).split()


def load():
    import torch
    if not hasattr(torch.jit, "script"): torch.jit.script = lambda f=None, *a, **k: f  # gone in new torch; voxcpm only decorates with it
    from voxcpm import VoxCPM
    return VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False, device="cuda" if torch.cuda.is_available() else "cpu")


def say(m, how, text, seed, ref=None):
    import torch
    torch.manual_seed(seed)
    return m.generate(text=f"({how}){text}", cfg_value=2.0, inference_timesteps=10, **({"reference_wav_path": str(ref)} if ref else {}))


def read(m, heard, folder, lang, pages, hear=None, tries=3):
    """Every line in its own voice. hear(sound, rate, lang) -> the words another model hears; a line that is not heard right is said again."""
    import numpy as np, soundfile as sf
    out = Path(folder) / lang / "lines"; out.mkdir(parents=True, exist_ok=True); sr = m.tts_model.sample_rate; scores = {}
    for pg in pages:
        for i, x in enumerate(heard[pg]):
            path = out / f"{pg}_{i:02}.wav"
            if path.exists(): continue
            t = time.time(); best = (-1, None, "")
            for k in range(tries if hear else 1):
                parts = [say(m, x["how"], x[lang], 11 + i + 1000 * k, Path(folder) / lang / f"{w}.wav") for w in x["who"].split("+")]
                a = np.zeros(max(map(len, parts)), "float32")
                for p in parts: a[:len(p)] += p
                a /= max(1, np.abs(a).max()); h = hear(a, sr, lang) if hear else ""; n = len(words(x[lang])); pace = len(a) / sr / n
                score = difflib.SequenceMatcher(None, words(x[lang]), words(h)).ratio() - (.3 if n > 3 and not .16 < pace < .75 else 0) if hear else 0
                if score > best[0]: best = (score, a, h)
                if not hear or score > .93: break
            sf.write(str(path), best[1], sr); scores[path.stem] = [round(best[0], 2), best[2]]
            print("\nOK", lang, path.stem, x["who"], round(best[0], 2), round(len(best[1]) / sr, 1), "s,", round(time.time() - t), "s may", flush=True)
    return scores


def main(what, folder, lang, *rest):
    import soundfile as sf
    m = load(); (Path(folder) / lang).mkdir(parents=True, exist_ok=True)
    if what == "read": return read(m, json.loads(HEARD.read_text(encoding="utf-8")), folder, lang, rest[0].split(","))
    for take in rest or ("1", "2"):
        for who, (voice, vi, en) in CAST.items():
            path = Path(folder) / lang / f"{who}_{take}.wav"
            if not path.exists(): sf.write(str(path), say(m, voice, vi if lang == "vi" else en, 100 * int(take) + 7), m.tts_model.sample_rate); print("\nOK", path, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
