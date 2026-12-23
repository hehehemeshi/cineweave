"""Trial pictures for the picture book, on Colab.

  python3 colab/make_book_notebook.py make   -> colab/book_pilot4.ipynb
  python3 colab/make_book_notebook.py unpack <saved notebook> <folder>
How limbs are kept in order: a strong editing model; one person added at a time to an approved place; one gesture to a
picture, and hands that have nothing to do are out of sight; several drawings of each page, counted over by a second model.
How the look is kept: the good pictures of the first trial (runs/.../book/look) are the ground, and only the people are mended.
Models, all Apache 2.0 (read 2026-12-23): Qwen-Image-Edit-2511 with its Lightning 8-step LoRA, Qwen3-VL-8B-Instruct (counting). The movement cell is in git, commit cf3d0c7, for later.
"""
import base64
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
END = "No text, no letters, no moon, no modern objects, no magic glow, human ears."
LOOK = ROOT / "runs/pipe-unpaid-loaf-2/book/look"
PAINT = "Keep the hand-painted gouache and watercolour look of image 1 exactly: the same soft brush, paper grain, outlines, colours and light."
MAUD = "a grown woman of twenty-five: adult face with a defined jaw and cheekbones, adult height and proportions with a smaller head, warm tired merry brown eyes, brown hair pinned up under a white linen kerchief tied behind, a plain medieval brown wool gown with a round neck and no collar, sleeves rolled above the elbow, floury bare forearms"
CORIN = "a grown young man of twenty-five: adult face, tall and slight, longish fair hair over the ears, grey eyes, grave and gentle, a plain medieval knee-length grey wool coat with horn buttons, long grey wool trousers tucked into worn leather boots, a woven willow pack-basket on his back"
SHEET = "A full-length character picture of one person alone on plain pale paper, standing, facing three-quarters."
# name: (people wanted, loaves wanted, width, height, how many, [(references, what to do)])
PAGES = {
    "maud": (1, 0, 768, 1024, 5, [(["A_maud"], f"{PAINT} Redraw this girl as {MAUD}. The gown reaches her ankles; simple leather shoes. {SHEET} Arms hanging easily, a small ready smile, pretty and strong, not sad.")]),
    "corin": (1, 0, 768, 1024, 5, [(["A_corin"], f"{PAINT} Redraw this boy as {CORIN}. {SHEET} Arms hanging easily.")]),
    "sunnifa": (1, 0, 768, 1024, 4, [(["A_corin"], f"{PAINT} Instead of this boy draw his elder sister Sunnifa: a grown woman of thirty-five, tall and upright, fine stern adult face, black hair in one long thick plait over her shoulder, a long grey wool cloak to the ankles closed with a round clasp at the throat, her hands hidden under the cloak. No basket. {SHEET}")]),
    "tibb": (1, 0, 768, 1024, 4, [(["A_corin"], f"{PAINT} Instead of this boy draw old Tibb: a man of seventy, short and round, red cheeks, white side-whiskers, sly kind eyes, a felt cap, a shaggy cream-white sheepskin coat to the knees with a rope belt, brown wool trousers, leather boots, big grey wool mittens. Medieval clothes, no jeans, no zip. No basket. {SHEET}")]),
    "p06": (2, 1, 1280, 704, 4, [(["A_p06_2"], f"{PAINT} Keep the stall, the lantern, the loaf, the snow and the village exactly. Change only the two people, in the same places: on the right the woman is {MAUD}; she laughs with her eyes shut, both hands on the board. On the left the man is {CORIN}; he looks at her, puzzled, his arms at his sides.")]),
    "p07": (2, 1, 1280, 704, 6, [(["A_p07_1"], f"{PAINT} Keep the stall, the lantern, the loaf in his two hands, the snow and the village exactly. Change only the two people, in the same places and postures: on the right the woman is {MAUD}; she smiles at him kindly. On the left the man is {CORIN}; he looks at her, astonished.")]),
    "p08": (1, 1, 1280, 704, 4, [(["A_p07_2"], f"{PAINT} The next moment: the woman is gone. The opening of the stall is shut from the roof to the board by a wooden plank shutter, and the lantern is behind it, so that only a thin warm line of light shows under the shutter and falls on the snow. The man stands alone in the same place on the left, looking at the shut planks, stricken; he is {CORIN}; he holds the small round loaf against his chest with both arms. Only one person.")]),
    "p09": (1, 1, 1280, 704, 4, [(["A_p09_2"], f"{PAINT} Keep the street, the snow, the footprints and the night sky. Change only the person: he is {CORIN}. He stands at the door and knocks with his raised right fist; under his left arm he holds one small round brown loaf, smaller than his head. The windows are dark. Only one person.")]),
}
ASK = ("Look at this picture-book illustration very carefully, limb by limb. Answer with one JSON object and nothing else: "
       '{"people": number of people, "hands": [number of visible hands of each person], "legs": [number of visible legs of each person], '
       '"stray_limb": true if any arm, hand or leg belongs to nobody or grows from a wrong place, "merged": true if two bodies run into each other, '
       '"child": true if any person looks like a child, "loaves": number of loaves, "loaf_too_big": true if a loaf is bigger than a head}')

CELLS = [
    ("md", "# Sách tranh: vẽ thử lần 4, giữ nét đẹp lần 1, sửa người\n\nChọn GPU **A100** (Runtime > Change runtime type), bấm **Run all**, chờ chữ **DONE**, rồi **File > Save a copy in GitHub**, nhánh `claude/dunsany-dataset`, một lần thôi. Không cần khóa hay token nào. Khoảng 30 phút."),
    ("code", "# 1. Libraries and the job\n!pip install -q diffusers==0.43.0 'bitsandbytes>=0.48' peft accelerate\nimport json, os, gc, time, io, math, re, base64, torch\nfrom PIL import Image\nJOB = json.loads(r'''__JOB__''')\nos.makedirs('out', exist_ok=True)\nassert torch.cuda.is_available(), 'Chua chon GPU: Runtime > Change runtime type'\nT0 = time.time()\nGB = torch.cuda.get_device_properties(0).total_memory / 1e9\nprint(torch.cuda.get_device_name(0), round(GB), 'GB')\nassert GB > 35, 'Can GPU A100: Runtime > Change runtime type'"),
    ("code", """# 2. The good pictures of the first trial, the ground for these
ref = {n: Image.open(io.BytesIO(base64.b64decode(b))).convert('RGB') for n, b in JOB['look'].items()}
print(list(ref))"""),
    ("code", """# 3. The strong editing model, made small enough for the card
from diffusers import BitsAndBytesConfig as DQ, FlowMatchEulerDiscreteScheduler, PipelineQuantizationConfig, QwenImageEditPlusPipeline
from transformers import BitsAndBytesConfig as TQ
q = PipelineQuantizationConfig(quant_mapping={'transformer': DQ(load_in_8bit=True), 'text_encoder': TQ(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=torch.bfloat16)})
sch = FlowMatchEulerDiscreteScheduler.from_config({'base_image_seq_len': 256, 'base_shift': math.log(3), 'max_image_seq_len': 8192, 'max_shift': math.log(3), 'num_train_timesteps': 1000, 'shift': 1.0, 'shift_terminal': None, 'time_shift_type': 'exponential', 'use_dynamic_shifting': True})
big = QwenImageEditPlusPipeline.from_pretrained(JOB['qwen'], scheduler=sch, quantization_config=q, torch_dtype=torch.bfloat16)
big.load_lora_weights(JOB['fast'], weight_name=JOB['fast_file'])
big.to('cuda'); big.set_progress_bar_config(disable=True)
def draw(prompt, refs, seed, w, h):
    return big(image=refs, prompt=prompt, true_cfg_scale=1.0, num_inference_steps=8, width=w, height=h, generator=torch.Generator('cuda').manual_seed(seed)).images[0]
print('ready', round(time.time() - T0), 's')"""),
    ("code", """# 4. The pages, one person added at a time
for pg, (people, loaves, w, h, n_, steps) in JOB['pages'].items():
    for seed in range(1, n_ + 1):
        t = time.time(); prev = None
        for refs, todo in steps:
            prev = draw(f"{todo} {JOB['end']}", [prev if n == 'prev' else ref[n] for n in refs], seed, w, h)
        prev.save(f'out/{pg}_{seed}.png'); print(pg, seed, round(time.time() - t), 's')
big = None; gc.collect(); torch.cuda.empty_cache()"""),
    ("code", """# 5. A second model counts people, hands and legs; the best come first
S = {}
try:
    from transformers import AutoModelForImageTextToText, AutoProcessor
    pr = AutoProcessor.from_pretrained(JOB['eye']); eye = AutoModelForImageTextToText.from_pretrained(JOB['eye'], dtype=torch.bfloat16).to('cuda')
    for pg, (people, loaves, w, h, n_, _) in JOB['pages'].items():
        for seed in range(1, n_ + 1):
            n = f'{pg}_{seed}'
            try:
                m = [{'role': 'user', 'content': [{'type': 'image', 'image': Image.open(f'out/{n}.png')}, {'type': 'text', 'text': JOB['ask']}]}]
                x = pr.apply_chat_template(m, add_generation_prompt=True, tokenize=True, return_dict=True, return_tensors='pt').to('cuda')
                a = pr.batch_decode(eye.generate(**x, max_new_tokens=200, do_sample=False)[:, x['input_ids'].shape[1]:], skip_special_tokens=True)[0]
                d = json.loads(re.search(r'[{].*[}]', a, re.S)[0])
                bad = 3 * (d['people'] != people) + 3 * bool(d['stray_limb']) + 3 * bool(d['merged']) + 3 * any(h > 2 for h in d['hands'] + d['legs']) + 2 * bool(d['child']) + (d['loaves'] != loaves) + bool(d['loaf_too_big'])
                S[n] = {'bad': bad, **d}
            except Exception as e: S[n] = {'bad': 99, 'error': repr(e)[:200]}
            print(n, S[n])
except Exception as e: print('KHONG DEM DUOC:', repr(e)[:400])
json.dump({'model': 'qwen', 'scores': S}, open('out/scores.json', 'w'))"""),
    ("code", """# 6. Look, and pack everything into this cell's output
import glob
from IPython.display import display, Image as Show
for pg, (people, loaves, w, h, n_, _) in JOB['pages'].items():
    o = sorted(range(1, n_ + 1), key=lambda s: S.get(f'{pg}_{s}', {}).get('bad', 50)); tw, th = w * 30 // 100, h * 30 // 100
    sheet = Image.new('RGB', (tw * min(n_, 3 if w > h else 5), th * (-(-n_ // 3) if w > h else 1)))
    for i, s in enumerate(o): c = 3 if w > h else 5; sheet.paste(Image.open(f'out/{pg}_{s}.png').resize((tw, th)), (tw * (i % c), th * (i // c)))
    print(pg, 'tot nhat truoc:', o); sheet.save('sheet.jpg', quality=70); display(Show(filename='sheet.jpg'))
R = {'scores.json': base64.b64encode(open('out/scores.json', 'rb').read()).decode()}
for f in sorted(glob.glob('out/*.png')):
    b = io.BytesIO(); Image.open(f).convert('RGB').save(b, 'JPEG', quality=85); R[os.path.basename(f)[:-3] + 'jpg'] = base64.b64encode(b.getvalue()).decode()
print(len(R), 'files', round(sum(map(len, R.values())) / 1e6, 1), 'MB', round((time.time() - T0) / 60), 'phut')
print('BOOK<' + json.dumps(R) + '>END')
print('DONE. Now: File > Save a copy in GitHub')"""),
]


def make():
    job = {"qwen": "Qwen/Qwen-Image-Edit-2511", "fast": "lightx2v/Qwen-Image-Edit-2511-Lightning", "fast_file": "Qwen-Image-Edit-2511-Lightning-8steps-V1.0-bf16.safetensors",
           "eye": "Qwen/Qwen3-VL-8B-Instruct", "end": END, "pages": PAGES, "ask": ASK,
           "look": {p.stem: base64.b64encode(p.read_bytes()).decode() for p in sorted(LOOK.glob("A_*.jpg"))}}
    text = json.dumps(job, ensure_ascii=False)
    assert "'''" not in text
    cells = []
    for kind, src in CELLS:
        c = {"cell_type": "markdown" if kind == "md" else "code", "metadata": {}, "source": src.replace("__JOB__", text).splitlines(True)}
        if kind == "code":
            c.update(execution_count=None, outputs=[])
        cells.append(c)
    nb = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "A100", "provenance": []}, "kernelspec": {"display_name": "Python 3", "name": "python3"}}, "nbformat": 4, "nbformat_minor": 0}
    out = ROOT / "colab/book_pilot4.ipynb"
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
    make() if sys.argv[1] == "make" else unpack(sys.argv[2], sys.argv[3])
