"""Runs on Kaggle (GPU T4 x2), started by colab/kaggle.py, or on one T4 of Colab (pictures only): python kaggle_job.py voice | draw '<json list of pictures>' | both '<json>' (one after the other: only one GPU run at a time)
A picture is {page, seed, steps: 4|8, area: pixels of each reference}.
The painter must be in 8 bits: in 4 bits (nf4, whole) it came out speckled, with strange faces, and in plain fp16 black (trial of 2026-12-23).
So it lies across both cards; a single T4 is too small for it."""
import json, math, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("CW_OUT", "/kaggle/working/out"))  # on Colab: CW_OUT=/content/out
BIG = "Qwen/Qwen-Image-Edit-2511"
REPO, REV = "seochan99/Qwen-Image-Edit-2511-bnb-nf4", "13ad7a9d0890fc08014b7765e0be274093cbe7b9"  # Apache 2.0; its reader in 4 bits, small parts and vae
FAST = "lightx2v/Qwen-Image-Edit-2511-Lightning"
T0 = time.time()


def say(*a):
    print(f"[{round(time.time() - T0)} s]", *a, flush=True)


def hand_over(only=None):
    """every result also goes into the log, in pieces: Kaggle lets the log be read far more often than the output files"""
    import base64, io
    for f in [only] if only else sorted(OUT.glob("*.ogg")):
        if f.suffix == ".png":
            from PIL import Image
            b = io.BytesIO(); Image.open(f).convert("RGB").save(b, "JPEG", quality=88); name, data = f.stem + ".jpg", b.getvalue()
        else:
            name, data = f.name, f.read_bytes()
        t = base64.b64encode(data).decode()
        for i in range(0, len(t), 60000):
            print(f"FILE<{name}|{i // 60000}|{t[i:i + 60000]}>END", flush=True)


def refs(page):
    from PIL import Image
    import collage
    import make_book_notebook as book
    look = lambda n: Image.open(next(book.LOOK.glob(n + ".*")))
    cuts = {p.stem[2:]: Image.open(p).convert("RGBA") for p in book.LOOK.glob("P_*.*")}
    *_, w, h, _, steps = {**book.PAGES, **book.TRIAL, **book.NEW, **book.EDIT}[page]
    assert len(steps) == 1, "only pages painted once"
    ims = []
    for n in steps[0][0]:
        if isinstance(n, str):
            ims.append(look(n).convert("RGB")); continue
        im = look(n["on"]).convert("RGB")
        if n["crop"]:
            x, y, cw, ch = n["crop"]; im = im.crop((x, y, x + cw, y + ch)).resize((1280, 704), 3)
        ims.append(collage.compose(im, n["people"], cuts, front=n["front"]))
    said = steps[0][1]  # a page that has its own red light (the coal, the red window) is not told "no magic glow"
    return ims, f"{said} {book.END.replace(' no magic glow,', '') if 'red light' in said or 'red glow' in said else book.END}", w, h


def read(jobs):
    """the text model reads every request once; what it understood is kept on disk"""
    import torch
    from diffusers import QwenImageEditPlusPipeline
    pipe = QwenImageEditPlusPipeline.from_pretrained(REPO, revision=REV, transformer=None, vae=None, torch_dtype=torch.bfloat16)
    from diffusers.pipelines.qwenimage.pipeline_qwenimage_edit_plus import CONDITION_IMAGE_SIZE, calculate_dimensions
    pipe.text_encoder.to("cuda")
    for page in sorted({j["page"] for j in jobs}):
        ims, prompt, *_ = refs(page)
        small = []
        for im in ims:
            cw, ch = calculate_dimensions(CONDITION_IMAGE_SIZE, im.width / im.height)
            small.append(pipe.image_processor.resize(im, ch, cw))
        with torch.no_grad():
            e, _ = pipe.encode_prompt(prompt=prompt, image=small, device="cuda")
        torch.save(e.cpu(), f"/tmp/{page}.pt"); ims[0].save(OUT / f"{page}_layout.jpg"); say("read", page, tuple(e.shape))


def lean_attention():
    import torch
    import torch.nn.functional as F
    real = F.scaled_dot_product_attention

    def attention(query, key, value, attn_mask=None, **kw):
        # a T4 has no lean attention for bf16; without this it needs many GB
        if query.dtype != torch.bfloat16:
            return real(query, key, value, attn_mask=attn_mask, **kw)
        d = torch.half if value.abs().max() < 6e4 else torch.float32
        m = attn_mask if attn_mask is None or attn_mask.dtype == torch.bool else attn_mask.to(d)
        return real(query.to(d), key.to(d), value.to(d), attn_mask=m, **kw).to(torch.bfloat16)
    F.scaled_dot_product_attention = attention


def klein(jobs, part=None):
    """FLUX.2 klein 4B, Apache 2.0, small enough for one T4: first the reader alone, then the painter alone"""
    name, rev = "black-forest-labs/FLUX.2-klein-4B", "main"
    if part is None:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "diffusers==0.43.0", "accelerate"], check=True); OUT.mkdir(parents=True, exist_ok=True)
        for p in ("klein-read", "klein-paint"):
            subprocess.run([sys.executable, "-u", __file__, p, json.dumps(jobs)], check=True, env={**os.environ, "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "HF_HUB_DISABLE_PROGRESS_BARS": "1"})
        return say("DONE", len(list(OUT.glob("klein_*.png"))), "pictures")
    import torch
    from diffusers import Flux2KleinPipeline
    if part == "read":
        from transformers import AutoModelForCausalLM
        lm = AutoModelForCausalLM.from_pretrained(name, revision=rev, subfolder="text_encoder", dtype=torch.bfloat16, device_map={"": 0})
        pipe = Flux2KleinPipeline.from_pretrained(name, revision=rev, transformer=None, vae=None, text_encoder=lm, torch_dtype=torch.bfloat16)
        for page in sorted({j["page"] for j in jobs}):
            with torch.no_grad():
                torch.save(pipe.encode_prompt(refs(page)[1], device="cuda")[0].cpu(), f"/tmp/k_{page}.pt")
            say("read", page)
        return
    lean_attention()
    from diffusers import Flux2Transformer2DModel
    net = Flux2Transformer2DModel.from_pretrained(name, revision=rev, subfolder="transformer", torch_dtype=torch.bfloat16, device_map={"": 0})
    pipe = Flux2KleinPipeline.from_pretrained(name, revision=rev, text_encoder=None, transformer=net, torch_dtype=torch.bfloat16)
    pipe.vae.to("cuda"); pipe.vae.enable_tiling(); pipe.set_progress_bar_config(disable=True); say("painter loaded")
    for j in jobs:
        t = time.time(); ims, _, w, h = refs(j["page"])
        with torch.no_grad():
            im = pipe(image=ims, prompt_embeds=torch.load(f"/tmp/k_{j['page']}.pt").to("cuda"), width=w, height=h, guidance_scale=1.0, num_inference_steps=4, generator=torch.Generator("cuda").manual_seed(j["seed"])).images[0]
        n = f"klein_{j['page']}_{j['seed']}.png"; im.save(OUT / n); say(n, round(time.time() - t), "s", round(torch.cuda.max_memory_allocated() / 2**30, 1), "GB")


def paint(jobs):
    import torch
    from diffusers import BitsAndBytesConfig, FlowMatchEulerDiscreteScheduler, QwenImageEditPlusPipeline, QwenImageTransformer2DModel
    import diffusers.pipelines.qwenimage.pipeline_qwenimage_edit_plus as P
    lean_attention()
    where = {k: 0 for k in ("pos_embed", "time_text_embed", "txt_norm", "img_in", "txt_in")} | {f"transformer_blocks.{i}": int(i > 28) for i in range(60)} | {"norm_out": 1, "proj_out": 1}
    net = QwenImageTransformer2DModel.from_pretrained(BIG, subfolder="transformer", torch_dtype=torch.bfloat16, quantization_config=BitsAndBytesConfig(load_in_8bit=True), device_map=where)
    say("painter loaded", [round(torch.cuda.memory_allocated(c) / 2**30, 1) for c in range(2)], "GB on the cards")
    s = math.log(3)
    sch = FlowMatchEulerDiscreteScheduler.from_config({"base_image_seq_len": 256, "base_shift": s, "max_image_seq_len": 8192, "max_shift": s, "num_train_timesteps": 1000, "shift": 1.0,
                                                       "shift_terminal": None, "time_shift_type": "exponential", "use_dynamic_shifting": True})
    pipe = QwenImageEditPlusPipeline.from_pretrained(REPO, revision=REV, transformer=net, text_encoder=None, scheduler=sch, torch_dtype=torch.bfloat16)
    pipe.vae.to("cuda"); pipe.vae.enable_tiling(); pipe.set_progress_bar_config(disable=True)
    encode = pipe.vae.encode
    pipe.vae.encode = lambda x, *a, **k: encode(x.to(pipe.vae.dtype), *a, **k)
    have, failed = 0, 0
    for j in jobs:
        name = "{page}_{seed}_{steps}_{area}".format(**j); t = time.time()
        try:
            if have != j["steps"]:
                if have:
                    net.delete_adapters("fast")
                # by hand and not through the pipeline, which would undo the spread over two cards
                sd = pipe.lora_state_dict(FAST, weight_name=f"Qwen-Image-Edit-2511-Lightning-{j['steps']}steps-V1.0-bf16.safetensors")
                net.load_lora_adapter(sd, prefix="transformer", adapter_name="fast"); have = j["steps"]
            ims, _, w, h = refs(j["page"]); P.VAE_IMAGE_SIZE = j["area"]
            torch.cuda.reset_peak_memory_stats()
            with torch.no_grad():
                im = pipe(image=ims, prompt_embeds=torch.load(f"/tmp/{j['page']}.pt").to("cuda", torch.bfloat16), true_cfg_scale=1.0, num_inference_steps=j["steps"], width=w, height=h,
                          generator=torch.Generator("cuda").manual_seed(j["seed"])).images[0]
            im.save(OUT / f"{name}.png"); hand_over(OUT / f"{name}.png"); say(name, round(time.time() - t), "s", [round(torch.cuda.max_memory_allocated(c) / 2**30, 1) for c in range(2)], "GB, darkest and lightest", im.convert("L").getextrema())
        except Exception as e:
            import traceback
            failed += 1; say(name, "FAILED", repr(e)[:600]); traceback.print_exc(); torch.cuda.empty_cache()
    sys.exit(bool(failed))


def draw(jobs):
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "diffusers==0.43.0", "bitsandbytes>=0.48", "peft", "accelerate"], check=True)
    OUT.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "HF_HUB_DISABLE_PROGRESS_BARS": "1", "HF_HOME": "/tmp/hf"}
    me = [sys.executable, __file__]
    subprocess.run([*me, "read", json.dumps(jobs)], check=True, env={**env, "CUDA_VISIBLE_DEVICES": "0"}); say("requests read")
    code = subprocess.run([*me, "paint", json.dumps(jobs)], env=env).returncode; say("DONE", code, len(list(OUT.glob("*.png"))), "pictures")
    sys.exit(code)


def voice():
    """the cells of drama_try.ipynb, off the small output disk; the voices are copied to the output"""
    import shutil
    OUT.mkdir(parents=True, exist_ok=True); os.makedirs("/tmp/drama", exist_ok=True); os.chdir("/tmp/drama")
    g = {}
    try:
        for c in json.loads((HERE / "drama_try.ipynb").read_text(encoding="utf-8"))["cells"]:
            if c["cell_type"] == "code" and "Audio(n)" not in "".join(c["source"]):
                exec("".join(c["source"]), g)
    finally:
        for f in [*Path(".").glob("*.ogg"), *Path(".").glob("*.log")]:
            shutil.copy(f, OUT)
    hand_over(); say("DONE", [f.name for f in OUT.glob("*.ogg")])
    assert list(OUT.glob("*.ogg")), "no voice came out"


OWN = {"corin": "Thưa cô, tôi là một chàng trai từ bên kia bức tường sang. Thứ bụi trắng cô đeo trên hai cánh tay ấy, nó đáng giá bao nhiêu? [pause] Cô lấy đôi ủng của tôi vậy. [anxious] Cô lấy cái áo này, áo tốt đấy."}


def drama():
    """the reading program (built once, kept as a Kaggle dataset, since building it here was stopped four times) and the model"""
    import glob, shutil
    OUT.mkdir(parents=True, exist_ok=True); os.makedirs("/tmp/drama", exist_ok=True); os.chdir("/tmp/drama")
    def sh(c): r = subprocess.run(c, shell=True, executable="/bin/bash", capture_output=True, text=True); say(c[:90], "->", r.returncode, (r.stdout + r.stderr)[-500:]); return r
    sh("find /kaggle/input -maxdepth 4 | head -20")
    got = glob.glob("/kaggle/input/**/audiocpp_cli", recursive=True) or glob.glob("/kaggle/input/**/cli.tgz", recursive=True)
    if got[0].endswith(".tgz"): sh(f"tar xzf {got[0]} -C /tmp/drama")
    else: shutil.copy(got[0], "/tmp/drama/audiocpp_cli")
    sh("chmod +x audiocpp_cli; L=$( (ldconfig -p | grep -o '/[^ ]*libcuda[.]so.*'; find /usr/lib64-nvidia /usr/local/nvidia -name 'libcuda.so*') 2>/dev/null | head -1); test -e /usr/lib/x86_64-linux-gnu/libcuda.so || ln -s $L /usr/lib/x86_64-linux-gnu/libcuda.so; ldd audiocpp_cli | grep -i 'not found'")
    sh("pip install -q huggingface_hub; HF_HUB_DISABLE_PROGRESS_BARS=1 hf download Jmica/Drama-3-GGUF drama-3-backbone-8bit-experts-Q3_K_S.gguf --revision 060acc8e5d9e5d16baf647c775dfe1a1438f5f35 --local-dir model 2>&1 | tail -2")
    return ["./audiocpp_cli", "--task", "tts", "--family", "fish_drama3", "--backend", "cuda", "--model", glob.glob("model/*.gguf")[0], "--threads", str(os.cpu_count()),
            "--session-option", "moe_cpu_expert_layers=24", "--session-option", "fish_drama3.context_length=4096", "--session-option", "fish_drama3.codec_window_frames=64",
            "--request-option", "text_chunk_size=2000", "--request-option", "postprocess_output=true"]


def own(jobs):
    """voices the model finds for itself, no sample: [{"who", "seed"}]"""
    cli = drama()
    for j in jobs:
        t = time.time(); n = f"{j['who']}_{j['seed']}"
        r = subprocess.run([*cli, "--text", OWN[j["who"]], "--max-tokens", "700", "--seed", str(j["seed"]), "--out", n + ".wav"], capture_output=True, text=True)
        say(n, r.returncode, round(time.time() - t), "s", "" if r.returncode == 0 else (r.stdout + r.stderr)[-400:])
        if r.returncode == 0:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", n + ".wav", "-ac", "1", "-c:a", "libopus", "-b:a", "64k", str(OUT / (n + ".ogg"))]); hand_over(OUT / (n + ".ogg"))
    say("DONE", [f.name for f in OUT.glob("*.ogg")])


def lines(job):
    """the book read aloud, every part in its own voice: {"lang", "pages", "seed" or "seeds", "only": [[page, line], ...] or nothing, "nocue": the same for lines read without their cue}.
    A voice reads all its lines in one go, so the model is loaded once for it. With several seeds every line is read once for each, to choose from: the files end in _s<seed>."""
    import glob, re
    book = HERE.parent / "runs/pipe-unpaid-loaf-2/book"; heard = json.loads((book / "heard.json").read_text("utf-8")); cast = json.loads((book / "voice/cast.json").read_text("utf-8"))["cast"]
    cli = drama(); lang = job["lang"]; only = job.get("only")
    # a line two say together ("corin+sunnifa") is read by each of them, to be laid one over the other: its files end in .<who>
    todo = [(p, n, {**x, "who": w, "end": "." + w if "+" in x["who"] else ""}) for p in job["pages"] for n, x in enumerate(heard[p]) if not only or [p, n] in only for w in x["who"].split("+")]
    seeds = job.get("seeds") or [job.get("seed", 7)]; plain = job.get("nocue") or []
    for who, seed in [(w, s) for w in dict.fromkeys(x["who"] for *_, x in todo) for s in seeds]:
        mine = [(p, n, x) for p, n, x in todo if x["who"] == who]; t = time.time()
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(book / "voice" / cast[who]["file"]), "-ac", "1", who + ".wav"], check=True)
        ref = json.dumps([{"audio_path": os.path.abspath(who + ".wav"), "text": "<|speaker:0|> " + cast[who]["text"]}], ensure_ascii=False)
        def cue(x):  # the first word or two of how the line is meant, as the model takes it; nothing that slows the teller down, and no whispering
            c = " ".join(x.get("how", "").split(",")[0].split()[:3]); c = {"hushed": "quiet"}.get(c, c)
            return f"[{c}] " if job.get("cue", True) and [x["p"], x["n"]] not in plain and c and c.split()[0] not in ("slow", "slower", "simple", "even", "light", "offhand") else ""
        text = ["<|speaker:0|> " + cue({**x, "p": p, "n": n}) + " ".join(x[lang].split()) for p, n, x in mine]
        base = [*cli, "--max-tokens", "1200", "--seed", str(seed), "--request-option", "multi_reference_cond=" + ref]
        d = f"all_{who}_{seed}"; os.makedirs(d, exist_ok=True); Path(d + ".txt").write_text("\n".join(text) + "\n", encoding="utf-8")
        r = subprocess.run([*base, "--batch-text-file", d + ".txt", "--out-dir", d, "--batch-manifest-out", d + ".json"], capture_output=True, text=True)
        wavs = sorted(glob.glob(d + "/**/*.wav", recursive=True), key=lambda f: [int(q) if q.isdigit() else q for q in re.split(r"(\d+)", f)])
        say(who, len(mine), "lines in one go:", r.returncode, round(time.time() - t), "s,", len(wavs), "files", wavs[:3], (r.stdout + r.stderr)[-700:] if r.returncode or len(wavs) != len(mine) else "",
            Path(d + ".json").read_text()[:500] if os.path.exists(d + ".json") else "no list")
        if r.returncode or len(wavs) != len(mine):  # then line by line, as before
            wavs = []
            for k, line in enumerate(text):
                t = time.time(); f = f"{d}/one_{k}.wav"; r = subprocess.run([*base, "--text", line, "--out", f], capture_output=True, text=True)
                say(who, k, r.returncode, round(time.time() - t), "s", "" if r.returncode == 0 else (r.stdout + r.stderr)[-300:]); wavs.append(f if r.returncode == 0 else None)
        for (p, n, x), w in zip(mine, wavs):
            if w:
                o = OUT / (f"{lang}_{p}_{n:02d}" + (f"_s{seed}" if len(seeds) > 1 else "") + x["end"] + ".ogg"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", w, "-ac", "1", "-c:a", "libopus", "-b:a", "64k", str(o)]); hand_over(o)
    got = len(list(OUT.glob("*.ogg"))); say("DONE", got, "of", len(todo) * len(seeds), "lines"); assert got == len(todo) * len(seeds)


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "voice":
        voice()
    elif what == "both":
        codes = [subprocess.run([sys.executable, "-u", __file__, *a]).returncode for a in (["voice"], ["draw", sys.argv[2]])]
        say("BOTH DONE, voice and pictures:", codes)
    else:
        {"own": own, "lines": lines, "draw": draw, "read": read, "paint": paint, "klein": klein, "klein-read": lambda j: klein(j, "read"), "klein-paint": lambda j: klein(j, "paint")}[what](json.loads(sys.argv[2]))
