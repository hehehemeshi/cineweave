# CineWeave: ve nhan vat net truyen tranh tren GPU cua Colab, luu ket qua ve Google Drive.
# Runtime > Change runtime type > T4 GPU, roi Runtime > Run all. Khi duoc hoi, cho phep truy cap Drive.
import subprocess, sys, os, io, json, base64, time, traceback, gc, math
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
if not os.path.isdir("/content/drive/MyDrive"):
    try:                                   # trong notebook: gan Drive; qua SSH thi buoc nay khong lam duoc, bo qua
        from google.colab import drive
        drive.mount("/content/drive")
    except Exception as e:
        print("khong gan duoc Drive:", e)
OUT = "/content/drive/MyDrive/cineweave-art/out" if os.path.isdir("/content/drive/MyDrive") else "/content/cineweave-out"
print("ket qua luu vao", OUT)
os.makedirs(OUT, exist_ok=True)
T0 = time.time()


def log(*a):
    line = f"[{time.time() - T0:7.0f}s] " + " ".join(str(x) for x in a)
    print(line, flush=True)
    with open(OUT + "/log.txt", "a") as f:
        f.write(line + "\n")


def dump(name, im):
    """In ban ve vao nhat ky cua lan chay (JPEG, base64, moi dong 4000 ky tu) de tai ve bang lenh doc nhat ky
    (tools/kaggle_art.py fetch): lenh liet ke tep ket qua cua Kaggle hay bi gioi han luot goi hang gio lien."""
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "JPEG", quality=95, subsampling=0)
    s = base64.b64encode(buf.getvalue()).decode()
    for i in range(0, len(s), 4000):
        print(f"IMG|{name}|{i // 4000:04d}|{s[i:i + 4000]}", flush=True)
    print(f"END|{name}|{len(s)}", flush=True)


open(OUT + "/log.txt", "w").write("")
try:
    log("cai thu vien")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "diffusers>=0.43", "transformers", "accelerate", "bitsandbytes", "gguf", "peft", "sentencepiece"], check=True)
    import torch
    from PIL import Image
    from huggingface_hub import hf_hub_download
    from diffusers import QwenImageEditPlusPipeline, QwenImageTransformer2DModel, GGUFQuantizationConfig, FlowMatchEulerDiscreteScheduler
    from diffusers.pipelines.qwenimage import pipeline_qwenimage_edit_plus as _mod
    from diffusers.pipelines.qwenimage.pipeline_qwenimage_edit_plus import calculate_dimensions
    _mod.VAE_IMAGE_SIZE = CFG.get("ref_area", 704 * 704)          # anh tham chieu nho hon -> it token hon, vua bo nho T4
    from transformers import Qwen2_5_VLForConditionalGeneration, BitsAndBytesConfig
    import diffusers, transformers
    log("torch", torch.__version__, "diffusers", diffusers.__version__, "transformers", transformers.__version__)
    log("gpu", torch.cuda.get_device_name(0), round(torch.cuda.get_device_properties(0).total_memory / 2**30, 1), "GB")

    BASE = "Qwen/Qwen-Image-Edit-2509"
    GGUF = CFG["gguf"]
    IN = {k: Image.open(io.BytesIO(base64.b64decode(v))).convert("RGB") for k, v in INPUTS.items()}
    made = {}

    def pic(name):
        return made[name] if name in made else IN[name]

    def free():
        gc.collect(); torch.cuda.empty_cache()

    def prep(j):
        """crop = [x0, y0, canh]: chi dua cho model mot vung cua anh dau vao (vi du cai dau), phong len bang kich thuoc anh ra."""
        if "crop" in j and not j.get("_cut") and j["images"][0] in IN:
            x0, y0, c = j["crop"]
            IN[j["out"] + "__in"] = IN[j["images"][0]].crop((x0, y0, x0 + c, y0 + c)).resize((j["w"], j["h"]), Image.LANCZOS)
            j["images"], j["_cut"] = [j["out"] + "__in"], True

    def encode(jobs):
        """Ma hoa loi nhac (kem anh) bang bo ma hoa 4-bit, roi giai phong no truoc khi nap model ve."""
        log("nap bo ma hoa van ban")
        te = Qwen2_5_VLForConditionalGeneration.from_pretrained(BASE, subfolder="text_encoder", torch_dtype=torch.bfloat16, device_map={"": 0},
                                                              quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16))
        pipe = QwenImageEditPlusPipeline.from_pretrained(BASE, text_encoder=te, transformer=None, vae=None, torch_dtype=torch.bfloat16)
        for j in jobs:
            prep(j)
            if any(n not in made and n not in IN for n in j["images"]):
                log("  bo qua", j["out"], "(thieu anh dau vao)"); continue
            cond = []
            for n in j["images"]:
                im = pic(n); w, h = calculate_dimensions(384 * 384, im.width / im.height)
                cond.append(im.resize((w, h), Image.LANCZOS))
            with torch.no_grad():
                e, m = pipe.encode_prompt(prompt=j["prompt"], image=cond, device="cuda")
            j["emb"] = e.float().cpu(); j["mask"] = None if m is None else m.cpu()
            log("  ma hoa", j["out"], tuple(e.shape))
        del pipe, te; free()

    def draw(jobs):
        log("tai va nap model ve", GGUF)
        path = hf_hub_download("QuantStack/Qwen-Image-Edit-2509-GGUF", GGUF)
        tr = QwenImageTransformer2DModel.from_single_file(path, quantization_config=GGUFQuantizationConfig(compute_dtype=torch.bfloat16), torch_dtype=torch.bfloat16, config=BASE, subfolder="transformer")
        sched = FlowMatchEulerDiscreteScheduler.from_config(dict(base_image_seq_len=256, base_shift=math.log(3), invert_sigmas=False, max_image_seq_len=8192, max_shift=math.log(3),
                                                                 num_train_timesteps=1000, shift=1.0, shift_terminal=None, stochastic_sampling=False, time_shift_type="exponential",
                                                                 use_beta_sigmas=False, use_dynamic_shifting=True, use_exponential_sigmas=False, use_karras_sigmas=False))
        pipe = QwenImageEditPlusPipeline.from_pretrained(BASE, transformer=tr, text_encoder=None, scheduler=sched, torch_dtype=torch.bfloat16)
        pipe.load_lora_weights("lightx2v/Qwen-Image-Lightning", weight_name=f"Qwen-Image-Edit-2509/Qwen-Image-Edit-2509-Lightning-{CFG['steps']}steps-V1.0-bf16.safetensors")
        if torch.cuda.device_count() > 1:                           # Kaggle co 2 card T4: chia cac khoi cua model ra hai card
            def mv(x, d):
                if torch.is_tensor(x):
                    return x.to(d)
                if isinstance(x, (list, tuple)):
                    return type(x)(mv(v, d) for v in x)
                if isinstance(x, dict):
                    return {k: mv(v, d) for k, v in x.items()}
                return x

            def on(dev):
                return lambda m, args, kwargs: (mv(args, dev), mv(kwargs, dev))

            tr.to("cuda:0")
            blocks = tr.transformer_blocks
            cut = int(len(blocks) * CFG.get("split", 0.5))
            for i, blk in enumerate(blocks):
                dev = "cuda:0" if i < cut else "cuda:1"
                blk.to(dev); blk.register_forward_pre_hook(on(dev), with_kwargs=True)
            for m in (tr.norm_out, tr.proj_out):
                m.register_forward_pre_hook(on("cuda:0"), with_kwargs=True)
            log("chia model:", cut, "khoi tren card 0,", len(blocks) - cut, "khoi tren card 1")
            pipe.vae.to("cuda:0")
        else:
            pipe.to("cuda")
        pipe.vae.enable_tiling()
        log("vram sau khi nap", [round(torch.cuda.memory_allocated(d) / 2**30, 1) for d in range(torch.cuda.device_count())], "GB")
        for j in jobs:
            if "emb" not in j:
                continue
            t = time.time()
            imgs = [pic(n) for n in j["images"]]
            _mod.VAE_IMAGE_SIZE = j.get("ref_area", CFG.get("ref_area", 704 * 704))     # hai anh tham chieu thi moi anh phai nho hon
            torch.cuda.reset_peak_memory_stats()
            try:
              with torch.no_grad():
                im = pipe(image=imgs, prompt_embeds=j["emb"].to("cuda", torch.bfloat16), prompt_embeds_mask=None if j["mask"] is None else j["mask"].to("cuda"),
                          width=j["w"], height=j["h"], num_inference_steps=CFG["steps"], true_cfg_scale=1.0, generator=torch.Generator("cuda:0").manual_seed(j.get("seed", 1))).images[0]
            except Exception:
                log("  LOI khi ve", j["out"], traceback.format_exc()[-900:]); free(); continue
            made[j["out"]] = im
            im.save(f"{OUT}/{j['out']}.png")
            if CFG.get("dump"):
                dump(j["out"], im)
            log("  ve xong", j["out"], f"{time.time() - t:.0f}s", "vram dinh", [round(torch.cuda.max_memory_allocated(d) / 2**30, 1) for d in range(torch.cuda.device_count())], "GB")
        del pipe, tr; free()

    for i, rnd in enumerate(ROUNDS):
        log("=== vong", i + 1, "/", len(ROUNDS), ":", len(rnd), "anh")
        encode(rnd); draw(rnd)
    log("XONG")
except BaseException:
    log("LOI\n" + traceback.format_exc())
    raise
