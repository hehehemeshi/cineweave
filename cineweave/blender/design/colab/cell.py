# CineWeave: ve nhan vat net truyen tranh tren GPU cua Colab, luu ket qua ve Google Drive.
# Runtime > Change runtime type > T4 GPU, roi Runtime > Run all. Khi duoc hoi, cho phep truy cap Drive.
import subprocess, sys, os, io, json, base64, time, traceback, gc, math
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


open(OUT + "/log.txt", "w").write("")
try:
    log("cai thu vien")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "diffusers>=0.43", "transformers", "accelerate", "bitsandbytes", "gguf", "peft", "sentencepiece"], check=True)
    import torch
    from PIL import Image
    from huggingface_hub import hf_hub_download
    from diffusers import QwenImageEditPlusPipeline, QwenImageTransformer2DModel, GGUFQuantizationConfig, FlowMatchEulerDiscreteScheduler
    from diffusers.pipelines.qwenimage.pipeline_qwenimage_edit_plus import calculate_dimensions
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

    def encode(jobs):
        """Ma hoa loi nhac (kem anh) bang bo ma hoa 4-bit, roi giai phong no truoc khi nap model ve."""
        log("nap bo ma hoa van ban")
        te = Qwen2_5_VLForConditionalGeneration.from_pretrained(BASE, subfolder="text_encoder", torch_dtype=torch.bfloat16, device_map={"": 0},
                                                              quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16))
        pipe = QwenImageEditPlusPipeline.from_pretrained(BASE, text_encoder=te, transformer=None, vae=None, torch_dtype=torch.bfloat16)
        for j in jobs:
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
        pipe.to("cuda"); pipe.vae.enable_tiling()
        log("vram sau khi nap", round(torch.cuda.memory_allocated() / 2**30, 1), "GB")
        for j in jobs:
            t = time.time()
            imgs = [pic(n) for n in j["images"]]
            with torch.no_grad():
                im = pipe(image=imgs, prompt_embeds=j["emb"].to("cuda", torch.bfloat16), prompt_embeds_mask=None if j["mask"] is None else j["mask"].to("cuda"),
                          width=j["w"], height=j["h"], num_inference_steps=CFG["steps"], true_cfg_scale=1.0, generator=torch.Generator("cuda").manual_seed(j.get("seed", 1))).images[0]
            made[j["out"]] = im
            im.save(f"{OUT}/{j['out']}.png")
            log("  ve xong", j["out"], f"{time.time() - t:.0f}s", "vram dinh", round(torch.cuda.max_memory_allocated() / 2**30, 1), "GB")
        del pipe, tr; free()

    for i, rnd in enumerate(ROUNDS):
        log("=== vong", i + 1, "/", len(ROUNDS), ":", len(rnd), "anh")
        encode(rnd); draw(rnd)
    log("XONG")
except BaseException:
    log("LOI\n" + traceback.format_exc())
    raise
