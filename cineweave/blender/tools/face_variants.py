"""Vẽ lại MỘT LẦN một vùng nhỏ trên mặt nhân vật (miệng mở, mắt nhắm) để làm cử động miệng và chớp mắt.

    python tools/face_variants.py tools/jobs_s1-1_3-faces.json

Mỗi job: {"src": hình cắt rời, "out": file biến thể, "center": [x, y] tâm khuôn mặt, "size": cạnh ô vuông quanh mặt,
          "masks": [[x, y, rx, ry], ...] các hình elip cần vẽ lại (toạ độ điểm ảnh của hình cắt rời),
          "prompt", "seed", "strength"}
Chỉ vùng trong elip thay đổi; phần còn lại và độ trong suốt của hình giữ nguyên.

Cũng dùng để sửa vật cầm tay: "erase": [[[x, y], ...], ...] là các đa giác bị xoá hẳn khỏi hình (làm trong suốt) trước khi vẽ,
"realpha": true thì trong elip độ trong suốt được tính lại theo nét vừa vẽ (khi vật mới thò ra ngoài hình cũ).
"""
import json
import sys

import cv2
import numpy as np
import torch
from diffusers import AutoencoderKL, EulerDiscreteScheduler, StableDiffusionXLInpaintPipeline
from huggingface_hub import hf_hub_download
from PIL import Image

PAPER = (214, 232, 240)   # BGR
N = 768
torch.set_num_threads(4)
dt = torch.bfloat16
vae = AutoencoderKL.from_pretrained("madebyollin/sdxl-vae-fp16-fix", torch_dtype=dt)
pipe = StableDiffusionXLInpaintPipeline.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", vae=vae, torch_dtype=dt,
                                                        variant="fp16")
pipe.load_lora_weights(hf_hub_download("ByteDance/SDXL-Lightning", "sdxl_lightning_8step_lora.safetensors"))
pipe.fuse_lora()
pipe.unload_lora_weights()
pipe.scheduler = EulerDiscreteScheduler.from_config(pipe.scheduler.config, timestep_spacing="trailing")

for j in json.load(open(sys.argv[1])):
    a = cv2.imread(j["src"], cv2.IMREAD_UNCHANGED)
    for poly in j.get("erase", []):
        cv2.fillPoly(a, [np.array(poly, np.int32)], (0, 0, 0, 0))
    al = a[..., 3:4] / 255.0
    flat = (a[..., :3] * al + np.array(PAPER) * (1 - al)).astype(np.uint8)
    s = j["size"]
    x0 = min(max(int(j["center"][0] - s / 2), 0), a.shape[1] - s)      # ô vẽ không tràn ra ngoài hình
    y0 = min(max(int(j["center"][1] - s / 2), 0), a.shape[0] - s)
    crop = cv2.resize(flat[y0:y0 + s, x0:x0 + s], (N, N), interpolation=cv2.INTER_CUBIC)
    k = N / s
    mask = np.zeros((N, N), np.uint8)
    for x, y, rx, ry in j["masks"]:
        cv2.ellipse(mask, (int((x - x0) * k), int((y - y0) * k)), (int(rx * k), int(ry * k)), 0, 0, 360, 255, -1)
    res = pipe(j["prompt"], image=Image.fromarray(crop[..., ::-1]), mask_image=Image.fromarray(mask), width=N, height=N,
               strength=j.get("strength", 0.8), num_inference_steps=8, guidance_scale=0.0,
               generator=torch.Generator().manual_seed(j.get("seed", 1))).images[0]
    res = np.array(res)[..., ::-1]
    soft = cv2.GaussianBlur(mask, (0, 0), 6)[..., None] / 255.0
    mix = (res * soft + crop * (1 - soft)).astype(np.uint8)
    small = cv2.resize(mix, (s, s), interpolation=cv2.INTER_AREA)
    msmall = cv2.resize(soft, (s, s), interpolation=cv2.INTER_AREA)[..., None]
    out = a.copy()
    out[y0:y0 + s, x0:x0 + s, :3] = (small * msmall + out[y0:y0 + s, x0:x0 + s, :3] * (1 - msmall)).astype(np.uint8)
    if j.get("realpha"):
        new = out[y0:y0 + s, x0:x0 + s]
        d = np.abs(new[..., :3].astype(np.int32) - np.array(PAPER)).sum(2)
        ink = cv2.morphologyEx((d > 45).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)) * 255
        hard = (msmall[..., 0] > 0.5)
        new[..., 3] = np.where(hard, ink, new[..., 3])
    cv2.imwrite(j["out"], out)
    print(j["out"], flush=True)
