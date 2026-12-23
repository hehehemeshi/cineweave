"""Sinh tranh MỘT LẦN bằng model mã nguồn mở SDXL chạy tại chỗ (CPU cũng chạy được, khoảng 1 phút mỗi tấm).

    python tools/gen_art.py tools/jobs_s1-1_characters.json

Cần: pip install torch diffusers transformers accelerate safetensors peft
"""
import sys, time, json, torch
from diffusers import StableDiffusionXLPipeline, EulerDiscreteScheduler, AutoencoderKL
from huggingface_hub import hf_hub_download
torch.set_num_threads(4)
dt = torch.bfloat16
vae = AutoencoderKL.from_pretrained("madebyollin/sdxl-vae-fp16-fix", torch_dtype=dt)
pipe = StableDiffusionXLPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=dt, variant="fp16")
pipe.load_lora_weights(hf_hub_download("ByteDance/SDXL-Lightning", "sdxl_lightning_8step_lora.safetensors"))
pipe.fuse_lora()
pipe.scheduler = EulerDiscreteScheduler.from_config(pipe.scheduler.config, timestep_spacing="trailing")
jobs = json.load(open(sys.argv[1]))
for j in jobs:
    t = time.time()
    g = torch.Generator().manual_seed(j.get("seed", 7))
    im = pipe(j["prompt"], num_inference_steps=8, guidance_scale=0.0, width=j.get("w", 768), height=j.get("h", 1152), generator=g).images[0]
    im.save(j["out"]); print(j["out"], round(time.time() - t), "s", flush=True)
