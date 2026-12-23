"""Trial pictures for the picture book, on Colab.

  python3 colab/make_book_notebook.py make A   -> colab/book_pilot3.ipynb
  python3 colab/make_book_notebook.py unpack <saved notebook> <folder>
How limbs are kept in order: a strong editing model; one person added at a time to an approved place; one gesture to a
picture, and hands that have nothing to do are out of sight; six drawings of each page, counted over by a second model.
Models, all Apache 2.0 (read 2026-12-23): FLUX.2-klein-base-4B (faces, empty place), Qwen-Image-Edit-2511 with its
Lightning 8-step LoRA (pages), Qwen3-VL-8B-Instruct (counting). The movement cell is in git, commit cf3d0c7, for later.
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
    "maud": "Maud, a grown woman of twenty-five with adult proportions, small and sturdy, brown hair pinned up under a white kerchief, plain ankle-length brown wool gown with sleeves rolled up, bare forearms white with flour, capable work-worn hands, tired merry eyes",
    "corin": "Corin, a grown man of twenty-five with adult proportions, tall and slight, fair hair, grey eyes, plain knee-length grey wool coat with horn buttons, long grey wool trousers, worn leather boots, a woven willow pack-basket on leather straps on his back, a grave polite face",
    "sunnifa": "Sunnifa, a grown woman of thirty-five, tall and upright, black hair in one long plait, long grey wool cloak with a clasp at the throat, a stern fine face, a long grey knotted cord in her hands",
    "tibb": "Tibb, a man of seventy, short and round, red cheeks, white side-whiskers, thick sheepskin coat, big wool mittens, sly kind eyes",
}
STAGE = ("an empty small baker's stall at night on a snowy village green, seen level from the front and a little from the left: a worn wooden board as wide as two people, "
         "a plank roof, a wooden plank shutter hinged above the board and propped open, one lit lantern at the left end of the board as the only light, "
         "low dark medieval stone cottages behind, open snow at the left. No people at all")
KEEP = "Keep the drawing style, the stall, the lantern and the village of image 1 exactly."
# page: (people wanted, [(references, what to do)]); "stage" is the empty place, "prev" the picture made by the step before
PAGES = {
    "p06": (1, [(["stage", "maud"], f"{KEEP} Put the woman from image 2 behind the board, in the middle, seen from the waist up, filling much of the frame. She laughs helplessly with her eyes shut, leaning forward, both hands flat on the board. One small round brown loaf lies beside the lantern. She is the only person.")]),
    "p07": (2, [(["stage", "maud"], f"{KEEP} Put the woman from image 2 behind the right half of the board, seen from the waist up, turned to the left, smiling kindly. Her two arms are folded behind her back, so that no hand is seen. She is the only person."),
                (["prev", "corin"], "Keep image 1 exactly as it is, with the woman, the stall and the lantern unchanged. Add the man from image 2 standing in the snow in front of the left end of the board, seen from the side, looking at the woman, grave and astonished. He holds one small round brown loaf in front of him in his two hands. Exactly two people, well apart from each other.")]),
    "p08": (1, [(["stage", "corin"], "Keep the drawing style, the stall and the village of image 1. The wooden shutter of the stall is now down and shut, so the stall is a closed plank wall, and the lantern light shows only as a thin warm line under the shutter. The man from image 2 stands alone in the snow close before the shut stall, seen from the side, staring at the planks, stricken. He holds one small round brown loaf against his chest under his folded arms. He is the only person.")]),
    "p09": (1, [(["corin"], "Draw in the same style as image 1: a wide picture, deep blue night, no lamp lit, only the pallor of snow; a row of low medieval stone cottages, all alike, each with a dark plank door and one small dark window. The man from image 1, small in the picture, stands before a door, seen from the side, and knocks on it with his one raised fist; his other arm presses one small round brown loaf to his side. His footprints in the snow go from door to door. He is the only person.")]),
}
ASK = ("Look at this picture-book illustration very carefully, limb by limb. Answer with one JSON object and nothing else: "
       '{"people": number of people, "hands": [number of visible hands of each person], "legs": [number of visible legs of each person], '
       '"stray_limb": true if any arm, hand or leg belongs to nobody or grows from a wrong place, "merged": true if two bodies run into each other, '
       '"child": true if any person looks like a child, "loaves": number of loaves, "loaf_too_big": true if a loaf is bigger than a head}')

CELLS = [
    ("md", "# Sách tranh: vẽ thử lần 3, chống hỏng tay chân\n\nChọn GPU **A100** (Runtime > Change runtime type), bấm **Run all**, chờ chữ **DONE**, rồi **File > Save a copy in GitHub**, nhánh `claude/dunsany-dataset`, một lần thôi. Không cần khóa hay token nào. Lần này lâu hơn vì mô hình lớn hơn."),
    ("code", "# 1. Libraries and the job\n!pip install -q diffusers==0.43.0 'bitsandbytes>=0.48' peft accelerate\nimport json, os, gc, time, io, math, re, base64, torch\nfrom PIL import Image\nJOB = json.loads(r'''__JOB__''')\nos.makedirs('out', exist_ok=True)\nassert torch.cuda.is_available(), 'Chua chon GPU: Runtime > Change runtime type'\nW, H, T0 = 1280, 704, time.time()\nGB = torch.cuda.get_device_properties(0).total_memory / 1e9\nprint(torch.cuda.get_device_name(0), round(GB), 'GB')\nassert GB > 35, 'Can GPU A100: Runtime > Change runtime type'"),
    ("code", """# 2. The four people and the empty place
from diffusers import Flux2KleinPipeline
pipe = Flux2KleinPipeline.from_pretrained(JOB['klein'], torch_dtype=torch.bfloat16).to('cuda')
def klein(prompt, w, h, seed, refs=None):
    k = {'image': refs} if refs else {}
    return pipe(prompt=prompt, width=w, height=h, guidance_scale=4.0, num_inference_steps=40, generator=torch.Generator('cuda').manual_seed(seed), **k).images[0]
ref = {}
for who, look in JOB['people'].items():
    ref[who] = klein(f"{JOB['style']}. Full-length character portrait of one person on a plain pale paper background, standing, facing three-quarters, arms hanging easily: {look}. {JOB['end']}", 768, 1024, 21)
ref['stage'] = klein(f"{JOB['style']}. {JOB['stage']}. {JOB['end']}", W, H, 21)
for n, im in ref.items(): im.save(f'out/ref_{n}.png')
print('refs', round(time.time() - T0), 's')"""),
    ("code", """# 3. The strong editing model, made small enough for the card. If it will not load, the first model draws the pages.
try:
    del pipe; gc.collect(); torch.cuda.empty_cache()
    from diffusers import BitsAndBytesConfig as DQ, FlowMatchEulerDiscreteScheduler, PipelineQuantizationConfig, QwenImageEditPlusPipeline
    from transformers import BitsAndBytesConfig as TQ
    q = PipelineQuantizationConfig(quant_mapping={'transformer': DQ(load_in_8bit=True), 'text_encoder': TQ(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=torch.bfloat16)})
    sch = FlowMatchEulerDiscreteScheduler.from_config({'base_image_seq_len': 256, 'base_shift': math.log(3), 'max_image_seq_len': 8192, 'max_shift': math.log(3), 'num_train_timesteps': 1000, 'shift': 1.0, 'shift_terminal': None, 'time_shift_type': 'exponential', 'use_dynamic_shifting': True})
    big = QwenImageEditPlusPipeline.from_pretrained(JOB['qwen'], scheduler=sch, quantization_config=q, torch_dtype=torch.bfloat16)
    big.load_lora_weights(JOB['fast'], weight_name=JOB['fast_file'])
    big.to('cuda')
    def draw(prompt, refs, seed):
        return big(image=refs, prompt=prompt, negative_prompt=' ', true_cfg_scale=1.0, guidance_scale=1.0, num_inference_steps=8, width=W, height=H, generator=torch.Generator('cuda').manual_seed(seed)).images[0]
    draw('Keep this picture as it is.', [ref['stage']], 1); MODEL = 'qwen'
except Exception as e:
    print('MO HINH LON KHONG NAP DUOC:', repr(e)[:600]); big = None; gc.collect(); torch.cuda.empty_cache()
    pipe = Flux2KleinPipeline.from_pretrained(JOB['klein'], torch_dtype=torch.bfloat16).to('cuda'); MODEL = 'klein'
    def draw(prompt, refs, seed): return klein(prompt, W, H, seed, refs)
print('MODEL', MODEL, round(time.time() - T0), 's')"""),
    ("code", """# 4. The pages, one person added at a time
for pg, (people, steps) in JOB['pages'].items():
    for seed in JOB['seeds']:
        t = time.time(); prev = None
        for refs, todo in steps:
            prev = draw(f"{todo} {JOB['end']}", [prev if n == 'prev' else ref[n] for n in refs], seed)
        prev.save(f'out/{pg}_{seed}.png'); print(pg, seed, round(time.time() - t), 's')
pipe = big = None; del draw; gc.collect(); torch.cuda.empty_cache()"""),
    ("code", """# 5. A second model counts people, hands and legs; the best come first
S = {}
try:
    from transformers import AutoModelForImageTextToText, AutoProcessor
    pr = AutoProcessor.from_pretrained(JOB['eye']); eye = AutoModelForImageTextToText.from_pretrained(JOB['eye'], dtype=torch.bfloat16).to('cuda')
    for pg, (people, _) in JOB['pages'].items():
        for seed in JOB['seeds']:
            n = f'{pg}_{seed}'
            try:
                m = [{'role': 'user', 'content': [{'type': 'image', 'image': Image.open(f'out/{n}.png')}, {'type': 'text', 'text': JOB['ask']}]}]
                x = pr.apply_chat_template(m, add_generation_prompt=True, tokenize=True, return_dict=True, return_tensors='pt').to('cuda')
                a = pr.batch_decode(eye.generate(**x, max_new_tokens=200, do_sample=False)[:, x['input_ids'].shape[1]:], skip_special_tokens=True)[0]
                d = json.loads(re.search(r'[{].*[}]', a, re.S)[0])
                bad = 3 * (d['people'] != people) + 3 * bool(d['stray_limb']) + 3 * bool(d['merged']) + 3 * any(h > 2 for h in d['hands'] + d['legs']) + 2 * bool(d['child']) + (d['loaves'] != 1) + bool(d['loaf_too_big'])
                S[n] = {'bad': bad, **d}
            except Exception as e: S[n] = {'bad': 99, 'error': repr(e)[:200]}
            print(n, S[n])
except Exception as e: print('KHONG DEM DUOC:', repr(e)[:400])
json.dump({'model': MODEL, 'scores': S}, open('out/scores.json', 'w'))"""),
    ("code", """# 6. Look, and pack everything into this cell's output
import glob
from IPython.display import display, Image as Show
k = len(JOB['seeds']) // 2
sheet = Image.new('RGB', (560 * k, 308 * 2 * len(JOB['pages'])))
for r, pg in enumerate(JOB['pages']):
    o = sorted(JOB['seeds'], key=lambda s: S.get(f'{pg}_{s}', {}).get('bad', 50))
    for i, s in enumerate(o): sheet.paste(Image.open(f'out/{pg}_{s}.png').resize((560, 308)), (560 * (i % k), 308 * (2 * r + i // k)))
    print(pg, 'tot nhat truoc:', o)
sheet.save('sheet.jpg', quality=70); display(Show(filename='sheet.jpg'))
R = {'scores.json': base64.b64encode(open('out/scores.json', 'rb').read()).decode()}
for f in sorted(glob.glob('out/*.png')):
    b = io.BytesIO(); Image.open(f).convert('RGB').save(b, 'JPEG', quality=85); R[os.path.basename(f)[:-3] + 'jpg'] = base64.b64encode(b.getvalue()).decode()
print(len(R), 'files', round(sum(map(len, R.values())) / 1e6, 1), 'MB', round((time.time() - T0) / 60), 'phut')
print('BOOK<' + json.dumps(R) + '>END')
print('DONE. Now: File > Save a copy in GitHub')"""),
]


def make(style):
    job = {"klein": "black-forest-labs/FLUX.2-klein-base-4B", "qwen": "Qwen/Qwen-Image-Edit-2511", "fast": "lightx2v/Qwen-Image-Edit-2511-Lightning",
           "fast_file": "Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors", "eye": "Qwen/Qwen3-VL-8B-Instruct",
           "style": STYLES[style], "end": END, "people": PEOPLE, "stage": STAGE, "pages": PAGES, "ask": ASK, "seeds": [1, 2, 3, 4, 5, 6]}
    text = json.dumps(job, ensure_ascii=False)
    assert "'''" not in text
    cells = []
    for kind, src in CELLS:
        c = {"cell_type": "markdown" if kind == "md" else "code", "metadata": {}, "source": src.replace("__JOB__", text).splitlines(True)}
        if kind == "code":
            c.update(execution_count=None, outputs=[])
        cells.append(c)
    nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "A100", "provenance": []}, "kernelspec": {"display_name": "Python 3", "name": "python3"}}, "nbformat": 4, "nbformat_minor": 0}
    out = ROOT / "colab/book_pilot3.ipynb"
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
        assert re.fullmatch(r"[\w.]+\.(jpg|mp4|json)", name), name
        (Path(folder) / name).write_bytes(base64.b64decode(data))
        print(name)


if __name__ == "__main__":
    make(sys.argv[2] if len(sys.argv) > 2 else "A") if sys.argv[1] == "make" else unpack(sys.argv[2], sys.argv[3])
