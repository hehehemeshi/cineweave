"""Sinh tranh MỘT LẦN bằng SDXL chạy tại chỗ (CPU chạy được, khoảng 1-3 phút mỗi tấm).

    python tools/gen_art.py jobs.json

Mỗi job: {"out", "prompt", "seed", "w", "h"} và tuỳ chọn:
  "ref": ảnh tham chiếu nhân vật, "ref_scale": 0-1   -> IP-Adapter giữ mặt, tóc, trang phục theo tấm chuẩn
  "pose": hình khung xương từ pose_guides.py, "pose_scale": 0-1 -> ControlNet OpenPose ép đúng dáng

Cần: pip install torch diffusers transformers accelerate safetensors peft
"""
import gc
import json
import sys
import time
from pathlib import Path

import torch
from diffusers import (AutoencoderKL, ControlNetModel, EulerDiscreteScheduler, StableDiffusionXLControlNetPipeline,
                       StableDiffusionXLPipeline)
from diffusers.utils import load_image
from huggingface_hub import hf_hub_download
from PIL import Image
from transformers import CLIPVisionModelWithProjection

torch.set_num_threads(4)
dt = torch.bfloat16
jobs = json.load(open(sys.argv[1]))
use_ref = any("ref" in j for j in jobs)
use_pose = any("pose" in j for j in jobs)
kw = {}
if use_ref:
    kw["image_encoder"] = CLIPVisionModelWithProjection.from_pretrained("h94/IP-Adapter", subfolder="models/image_encoder",
                                                                        torch_dtype=dt)
cls = StableDiffusionXLPipeline
if use_pose:
    kw["controlnet"] = ControlNetModel.from_pretrained("xinsir/controlnet-openpose-sdxl-1.0", torch_dtype=dt)
    cls = StableDiffusionXLControlNetPipeline
vae = AutoencoderKL.from_pretrained("madebyollin/sdxl-vae-fp16-fix", torch_dtype=dt)
pipe = cls.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=dt, variant="fp16", **kw)
pipe.load_lora_weights(hf_hub_download("ByteDance/SDXL-Lightning", "sdxl_lightning_8step_lora.safetensors"))
pipe.fuse_lora()
pipe.unload_lora_weights()
pipe.scheduler = EulerDiscreteScheduler.from_config(pipe.scheduler.config, timestep_spacing="trailing")
if use_ref:
    pipe.load_ip_adapter("h94/IP-Adapter", subfolder="sdxl_models", weight_name="ip-adapter-plus_sdxl_vit-h.safetensors")
pipe.vae.enable_tiling()
any_ref = next((j["ref"] for j in jobs if "ref" in j), None)

# Mã hoá prompt và ảnh tham chiếu trước, rồi bỏ các bộ mã hoá khỏi RAM (máy 16 GB mới đủ chỗ cho ControlNet).
with torch.no_grad():
    for j in jobs:
        j["_pe"], _, j["_pp"], _ = pipe.encode_prompt(j["prompt"], do_classifier_free_guidance=False)
        if use_ref:
            j["_ip"] = pipe.prepare_ip_adapter_image_embeds(load_image(j.get("ref") or any_ref), None, "cpu", 1, False)
pipe.text_encoder = pipe.text_encoder_2 = pipe.image_encoder = None
gc.collect()

for j in jobs:
    t = time.time()
    w, h = j.get("w", 768), j.get("h", 1152)
    a = dict(prompt_embeds=j["_pe"], pooled_prompt_embeds=j["_pp"], num_inference_steps=8, guidance_scale=0.0,
             width=w, height=h, generator=torch.Generator().manual_seed(j.get("seed", 7)))
    if use_ref:
        pipe.set_ip_adapter_scale(j.get("ref_scale", 0.4) if "ref" in j else 0.0)
        a["ip_adapter_image_embeds"] = j["_ip"]
    if use_pose:
        a["image"] = load_image(j["pose"]).resize((w, h)) if "pose" in j else Image.new("RGB", (w, h))
        a["controlnet_conditioning_scale"] = float(j.get("pose_scale", 0.9)) if "pose" in j else 0.0
    Path(j["out"]).parent.mkdir(parents=True, exist_ok=True)
    pipe(**a).images[0].save(j["out"])
    print(j["out"], round(time.time() - t), "s", flush=True)
