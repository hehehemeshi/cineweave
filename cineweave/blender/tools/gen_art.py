"""Sinh tranh MỘT LẦN bằng SDXL chạy tại chỗ (CPU chạy được, khoảng 1-2 phút mỗi tấm).

    python tools/gen_art.py jobs.json

Mỗi job: {"out", "prompt", "seed", "w", "h"} và tuỳ chọn {"ref": ảnh tham chiếu, "ref_scale": 0-1}.
Job có "ref" dùng IP-Adapter để giữ khuôn mặt, tóc, trang phục của nhân vật theo tấm chuẩn.

Cần: pip install torch diffusers transformers accelerate safetensors peft
"""
import json
import sys
import time
from pathlib import Path

import torch
from diffusers import AutoencoderKL, EulerDiscreteScheduler, StableDiffusionXLPipeline
from diffusers.utils import load_image
from huggingface_hub import hf_hub_download
from transformers import CLIPVisionModelWithProjection

torch.set_num_threads(4)
dt = torch.bfloat16
jobs = json.load(open(sys.argv[1]))
use_ref = any("ref" in j for j in jobs)
kw = {}
if use_ref:
    kw["image_encoder"] = CLIPVisionModelWithProjection.from_pretrained("h94/IP-Adapter", subfolder="models/image_encoder",
                                                                        torch_dtype=dt)
vae = AutoencoderKL.from_pretrained("madebyollin/sdxl-vae-fp16-fix", torch_dtype=dt)
pipe = StableDiffusionXLPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=dt,
                                                 variant="fp16", **kw)
pipe.load_lora_weights(hf_hub_download("ByteDance/SDXL-Lightning", "sdxl_lightning_8step_lora.safetensors"))
pipe.fuse_lora()
pipe.unload_lora_weights()
pipe.scheduler = EulerDiscreteScheduler.from_config(pipe.scheduler.config, timestep_spacing="trailing")
if use_ref:
    pipe.load_ip_adapter("h94/IP-Adapter", subfolder="sdxl_models", weight_name="ip-adapter-plus_sdxl_vit-h.safetensors")
for j in jobs:
    t = time.time()
    a = dict(num_inference_steps=8, guidance_scale=0.0, width=j.get("w", 768), height=j.get("h", 1152),
             generator=torch.Generator().manual_seed(j.get("seed", 7)))
    if use_ref:
        pipe.set_ip_adapter_scale(j.get("ref_scale", 0.6) if "ref" in j else 0.0)
        a["ip_adapter_image"] = load_image(j.get("ref") or jobs[0]["ref"])
    Path(j["out"]).parent.mkdir(parents=True, exist_ok=True)
    pipe(j["prompt"], **a).images[0].save(j["out"])
    print(j["out"], round(time.time() - t), "s", flush=True)
