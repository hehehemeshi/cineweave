"""Pictures and short movements for the picture book, on Colab.

  python3 colab/make_book_notebook.py make   -> colab/book_pilot.ipynb (two styles, pages 6 to 9, two moving pages each)
  python3 colab/make_book_notebook.py unpack <saved notebook> <folder>
Models: black-forest-labs/FLUX.2-klein-4B and Wan-AI/Wan2.2-TI2V-5B-Diffusers, both Apache 2.0, read 2026-12-23.
"""
import base64
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STYLES = {
    "A": "hand-painted gouache picture-book illustration, soft visible brushwork, paper grain, rounded simple shapes, warm lantern gold against deep snow blue, gentle and plain",
    "B": "classic picture-book illustration in fine dark ink line with loose transparent watercolour washes, white paper showing through, muted wool grey, bread brown and winter blue",
}
END = "No text, no letters, no moon, no modern objects, no magic glow, human ears."
PEOPLE = {
    "maud": "Maud, a small strong young woman baker, brown hair under a white kerchief, plain long brown gown with sleeves rolled up, flour to the elbows, tired merry eyes",
    "corin": "Corin, a tall slight young man, fair hair, grey eyes, plain knee-length grey wool coat with horn buttons, an empty pack on his back, a grave polite face",
}
STALL = ("a small baker's stall at night on a snowy village green, a worn wooden board under a raised plank shutter, one lantern on the board as the only light, "
         "dark stone cottages behind, breath smoking in the cold")
PAGES = {
    "p06": (["corin", "maud"], f"Medium shot, {STALL}. On the right behind the board Maud laughs helplessly, eyes screwed up, gripping the board with both floury hands. On the left in front of the board Corin blinks at her, puzzled and shy. A round brown loaf lies on the board."),
    "p07": (["corin", "maud"], f"Level side-on two-shot, {STALL}. On the left in front of the board Corin holds one round brown loaf in both hands and looks at Maud, grave and astonished. On the right behind the board Maud rests her floury hands on the wood with an easy kind smile. Both quite still."),
    "p08": (["corin", "maud"], f"Medium shot, {STALL}. On the right behind the board Maud reaches up with one hand to the edge of the raised wooden shutter, smiling. On the left Corin hugs a round brown loaf to his chest and leans toward her, frightened, his mouth open to speak."),
    "p09": (["corin"], "Wide shot, deep blue night, no lamp lit, only the pallor of snow. A row of low stone cottages, all alike, each with a dark door and a small dark window. Corin, small in the picture, hugs a round brown loaf to his chest with one arm and knocks at a door with his bare hand. Footprints in the snow go from door to door."),
}
MOVES = {
    "p07": "Painted picture-book illustration, the drawing style does not change. Fixed camera. Steam curls from the loaf, the lantern flame flickers, breath smokes; the young man lowers his eyes to the loaf and raises them again; the woman smiles. Slow and gentle.",
    "p08": "Painted picture-book illustration, the drawing style does not change. Fixed camera. The woman pulls the wooden shutter down; it drops shut between her and the young man, and the lantern light narrows to a thin line; he stands staring at the wood.",
}
NEG = "photorealistic, 3d render, style change, morphing face, extra fingers, extra limbs, text, subtitles, blurry, jpeg artifacts, camera shake, fast motion"

CELLS = [
    ("md", "# Sách tranh: vẽ thử trang 6 đến 9\n\nChọn GPU **A100** (Runtime > Change runtime type), bấm **Run all**, chờ chữ **DONE**, rồi **File > Save a copy in GitHub**, nhánh `claude/dunsany-dataset`, một lần thôi. Không cần khóa hay token nào."),
    ("code", "# 1. Libraries and the job\n!pip install -q diffusers==0.43.0 ftfy imageio imageio-ffmpeg accelerate\nimport json, os, gc, time, io, base64, zlib, torch\nfrom PIL import Image, ImageDraw\nJOB = json.loads(r'''__JOB__''')\nos.makedirs('out', exist_ok=True)\nassert torch.cuda.is_available(), 'Chua chon GPU: Runtime > Change runtime type'\nVRAM = torch.cuda.get_device_properties(0).total_memory / 1e9\nprint(torch.cuda.get_device_name(0), round(VRAM), 'GB')"),
    ("code", """# 2. The two people, then the four pages, in each style. The people's pictures are given to every page as references.
from diffusers import Flux2KleinPipeline
pipe = Flux2KleinPipeline.from_pretrained(JOB['flux'], torch_dtype=torch.bfloat16)
pipe.to('cuda') if VRAM > 20 else pipe.enable_model_cpu_offload()
def draw(prompt, refs, w, h, seed):
    k = {'image': refs} if refs else {}
    return pipe(prompt=prompt, width=w, height=h, guidance_scale=1.0, num_inference_steps=4, generator=torch.Generator('cuda').manual_seed(seed), **k).images[0]
for s, style in JOB['styles'].items():
    ref = {}
    for who, look in JOB['people'].items():
        ref[who] = draw(f"{style}. Full-length character portrait on a plain pale paper background, standing, facing three-quarters: {look}. {JOB['end']}", None, 768, 1024, 11)
        ref[who].save(f'out/{s}_{who}.png')
    for pg, (who, scene) in JOB['pages'].items():
        look = ' '.join(f"The person in reference image {i + 1} is {JOB['people'][n]}; keep the same face, hair and clothes." for i, n in enumerate(who))
        for seed in JOB['seeds']:
            t = time.time()
            draw(f"{style}. {scene} {look} {JOB['end']}", [ref[n] for n in who], 1280, 704, seed).save(f'out/{s}_{pg}_{seed}.png')
            print(s, pg, seed, round(time.time() - t, 1), 's')
del pipe; gc.collect(); torch.cuda.empty_cache()"""),
    ("code", """# 3. Look at them
from IPython.display import display, Image as Show
for s in JOB['styles']:
    fs = [f'out/{s}_{p}_{k}.png' for p in JOB['pages'] for k in JOB['seeds']]
    sheet = Image.new('RGB', (640 * len(JOB['seeds']), 352 * len(JOB['pages'])))
    for i, f in enumerate(fs):
        sheet.paste(Image.open(f).resize((640, 352)), (640 * (i % len(JOB['seeds'])), 352 * (i // len(JOB['seeds']))))
    sheet.save(f'out/{s}_sheet.jpg', quality=70); print('Kieu', s); display(Show(filename=f'out/{s}_sheet.jpg'))"""),
    ("code", """# 4. Two pages move, in each style (4 seconds each). A page that fails is told and skipped.
import numpy as np
from diffusers import AutoencoderKLWan, WanImageToVideoPipeline
from diffusers.utils import export_to_video
vae = AutoencoderKLWan.from_pretrained(JOB['wan'], subfolder='vae', torch_dtype=torch.float32)
wan = WanImageToVideoPipeline.from_pretrained(JOB['wan'], vae=vae, torch_dtype=torch.bfloat16)
wan.to('cuda') if VRAM > 35 else wan.enable_model_cpu_offload()
for s in JOB['styles']:
    for pg, move in JOB['moves'].items():
        t = time.time()
        try:
            im = Image.open(f"out/{s}_{pg}_{JOB['seeds'][0]}.png").convert('RGB')
            fr = wan(image=im, prompt=move, negative_prompt=JOB['neg'], width=1280, height=704, num_frames=97, num_inference_steps=30, guidance_scale=5.0, generator=torch.Generator('cuda').manual_seed(3)).frames[0]
            export_to_video(fr, f'out/{s}_{pg}_move.mp4', fps=24); print(s, pg, 'moves', round(time.time() - t), 's')
        except Exception as e:
            print('KHONG DUOC', s, pg, repr(e)[:300]); torch.cuda.empty_cache()"""),
    ("code", """# 5. Pack everything into this cell's output
import glob, subprocess, imageio_ffmpeg
R = {}
for f in sorted(glob.glob('out/*.png')):
    b = io.BytesIO(); Image.open(f).convert('RGB').save(b, 'JPEG', quality=85); R[os.path.basename(f)[:-3] + 'jpg'] = base64.b64encode(b.getvalue()).decode()
for f in sorted(glob.glob('out/*_move.mp4')):
    g = f.replace('.mp4', '.s.mp4')
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-i', f, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '25', g], check=True)
    R[os.path.basename(f)] = base64.b64encode(open(g, 'rb').read()).decode()
print(len(R), 'files', round(sum(map(len, R.values())) / 1e6, 1), 'MB')
print('BOOK<' + json.dumps(R) + '>END')
print('DONE. Now: File > Save a copy in GitHub')"""),
]


def make():
    job = {"flux": "black-forest-labs/FLUX.2-klein-4B", "wan": "Wan-AI/Wan2.2-TI2V-5B-Diffusers", "styles": STYLES, "end": END,
           "people": PEOPLE, "pages": PAGES, "moves": MOVES, "neg": NEG, "seeds": [1, 2]}
    text = json.dumps(job, ensure_ascii=False)
    assert "'''" not in text and "\\" not in text
    cells = []
    for kind, src in CELLS:
        c = {"cell_type": "markdown" if kind == "md" else "code", "metadata": {}, "source": src.replace("__JOB__", text).splitlines(True)}
        if kind == "code":
            c.update(execution_count=None, outputs=[])
        cells.append(c)
    nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "A100", "provenance": []}, "kernelspec": {"display_name": "Python 3", "name": "python3"}}, "nbformat": 4, "nbformat_minor": 0}
    out = ROOT / "colab/book_pilot.ipynb"
    out.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    print(out.relative_to(ROOT))


def unpack(nb, folder):
    d = json.loads(Path(nb).read_text(encoding="utf-8"))
    text = "".join("".join(o.get("text", [])) for c in d["cells"] for o in c.get("outputs", []))
    m = re.search(r"BOOK<(\{.*?\})>END", text, re.S)
    if not m:
        sys.exit("no pictures in this notebook's outputs: was it saved after the last cell ran?")
    Path(folder).mkdir(parents=True, exist_ok=True)
    for name, data in json.loads(m[1]).items():
        assert re.fullmatch(r"[\w.]+\.(jpg|mp4)", name), name
        (Path(folder) / name).write_bytes(base64.b64decode(data))
        print(name)


if __name__ == "__main__":
    make() if sys.argv[1] == "make" else unpack(sys.argv[2], sys.argv[3])
