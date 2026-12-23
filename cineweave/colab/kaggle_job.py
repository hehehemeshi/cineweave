"""Runs on Kaggle (GPU T4 x2), started by colab/kaggle.py, or on one T4 of Colab (pictures only): python kaggle_job.py voice | draw '<json list of pictures>'
A picture is {page, seed, steps: 4|8, area: pixels of each reference, half: compute in fp16}."""
import json, math, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("CW_OUT", "/kaggle/working/out"))  # on Colab: CW_OUT=/content/out
REPO, REV = "seochan99/Qwen-Image-Edit-2511-bnb-nf4", "13ad7a9d0890fc08014b7765e0be274093cbe7b9"  # Apache 2.0, 4 bits
FAST = "lightx2v/Qwen-Image-Edit-2511-Lightning"
T0 = time.time()


def say(*a):
    print(f"[{round(time.time() - T0)} s]", *a, flush=True)


def refs(page):
    from PIL import Image
    import collage
    import make_book_notebook as book
    look = lambda n: Image.open(next(book.LOOK.glob(n + ".*")))
    cuts = {p.stem[2:]: Image.open(p).convert("RGBA") for p in book.LOOK.glob("P_*.*")}
    *_, w, h, _, steps = book.PAGES[page]
    assert len(steps) == 1, "only pages painted once"
    ims = []
    for n in steps[0][0]:
        if isinstance(n, str):
            ims.append(look(n).convert("RGB")); continue
        im = look(n["on"]).convert("RGB")
        if n["crop"]:
            x, y, cw, ch = n["crop"]; im = im.crop((x, y, x + cw, y + ch)).resize((1280, 704), 3)
        ims.append(collage.compose(im, n["people"], cuts, front=n["front"]))
    return ims, f"{steps[0][1]} {book.END}", w, h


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


def paint(jobs):
    import torch
    import torch.nn.functional as F
    from diffusers import FlowMatchEulerDiscreteScheduler, QwenImageEditPlusPipeline, QwenImageTransformer2DModel
    import diffusers.pipelines.qwenimage.pipeline_qwenimage_edit_plus as P
    card = os.environ["CUDA_VISIBLE_DEVICES"]
    real = F.scaled_dot_product_attention

    def attention(query, key, value, attn_mask=None, **kw):
        # a T4 has no lean attention for bf16; without this it needs many GB
        if query.dtype != torch.bfloat16:
            return real(query, key, value, attn_mask=attn_mask, **kw)
        d = torch.half if value.abs().max() < 6e4 else torch.float32
        m = attn_mask if attn_mask is None or attn_mask.dtype == torch.bool else attn_mask.to(d)
        return real(query.to(d), key.to(d), value.to(d), attn_mask=m, **kw).to(torch.bfloat16)
    F.scaled_dot_product_attention = attention
    net = QwenImageTransformer2DModel.from_pretrained(REPO, revision=REV, subfolder="transformer", torch_dtype=torch.bfloat16)
    s = math.log(3)
    sch = FlowMatchEulerDiscreteScheduler.from_config({"base_image_seq_len": 256, "base_shift": s, "max_image_seq_len": 8192, "max_shift": s, "num_train_timesteps": 1000, "shift": 1.0,
                                                       "shift_terminal": None, "time_shift_type": "exponential", "use_dynamic_shifting": True})
    pipe = QwenImageEditPlusPipeline.from_pretrained(REPO, revision=REV, transformer=net, text_encoder=None, scheduler=sch, torch_dtype=torch.bfloat16)
    pipe.vae.to("cuda"); pipe.vae.enable_tiling(); pipe.set_progress_bar_config(disable=True)
    encode = pipe.vae.encode
    pipe.vae.encode = lambda x, *a, **k: encode(x.to(pipe.vae.dtype), *a, **k)
    now = {"d": torch.bfloat16, "steps": 0}; failed = 0
    net.register_forward_pre_hook(lambda m, a, k: (a, {n: v.to(now["d"]) if torch.is_tensor(v) and v.is_floating_point() else v for n, v in k.items()}), with_kwargs=True)
    for j in jobs:
        name = "{page}_{seed}_{steps}_{area}{x}".format(x="_half" if j.get("half") else "", **j); t = time.time()
        try:
            if now["steps"] != j["steps"]:
                if now["steps"]:
                    pipe.unload_lora_weights()
                pipe.load_lora_weights(FAST, weight_name=f"Qwen-Image-Edit-2511-Lightning-{j['steps']}steps-V1.0-bf16.safetensors"); now["steps"] = j["steps"]
            d = now["d"] = torch.half if j.get("half") else torch.bfloat16
            for m in net.modules():
                if hasattr(m, "compute_dtype"):
                    m.compute_dtype = d
            for p in [*net.parameters(), *net.buffers()]:
                if p.dtype in (torch.half, torch.bfloat16):
                    p.data = p.data.to(d)
            ims, _, w, h = refs(j["page"]); P.VAE_IMAGE_SIZE = j["area"]
            torch.cuda.reset_peak_memory_stats()
            with torch.no_grad():
                im = pipe(image=ims, prompt_embeds=torch.load(f"/tmp/{j['page']}.pt").to("cuda", d), true_cfg_scale=1.0, num_inference_steps=j["steps"], width=w, height=h,
                          generator=torch.Generator("cuda").manual_seed(j["seed"])).images[0]
            im.save(OUT / f"{name}.png"); say("card", card, name, round(time.time() - t), "s", round(torch.cuda.max_memory_allocated() / 2**30, 1), "GB, darkest and lightest", im.convert("L").getextrema())
        except Exception as e:
            import traceback
            failed += 1; say("card", card, name, "FAILED", repr(e)[:600]); traceback.print_exc(); torch.cuda.empty_cache()
    sys.exit(bool(failed))


def draw(jobs):
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "diffusers==0.43.0", "bitsandbytes>=0.48", "peft", "accelerate"], check=True)
    OUT.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "HF_HUB_DISABLE_PROGRESS_BARS": "1", "HF_HOME": "/tmp/hf"}
    me = [sys.executable, __file__]
    subprocess.run([*me, "read", json.dumps(jobs)], check=True, env={**env, "CUDA_VISIBLE_DEVICES": "0"}); say("requests read")
    subprocess.run([sys.executable, "-c", f"from huggingface_hub import snapshot_download as d; d({REPO!r}, revision={REV!r}, allow_patterns=['transformer/*'])"], check=True, env=env); say("painter downloaded")
    cards = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True, check=True).stdout.count("GPU ")
    ps = [subprocess.Popen([*me, "paint", json.dumps(jobs[c::2])], env={**env, "CUDA_VISIBLE_DEVICES": str(c)}) for c in range(cards) if jobs[c::cards]]
    codes = [p.wait() for p in ps]; say("DONE", codes, len(list(OUT.glob("*.png"))), "pictures")
    assert not any(codes)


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
    say("DONE", [f.name for f in OUT.glob("*.ogg")])
    assert list(OUT.glob("*.ogg")), "no voice came out"


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "voice":
        voice()
    else:
        {"draw": draw, "read": read, "paint": paint}[what](json.loads(sys.argv[2]))
