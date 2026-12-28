"""
Wan 2.2 14B image-to-video with ComfyUI on a free Kaggle GPU.

Runs the same workflow as Comfy Cloud's "Wan 2.2 14B Image to Video" template
(same model files, 4-step lightx2v LoRAs), but on Kaggle's free GPU instead of
a paid Comfy Cloud plan.

How to use (in a Kaggle notebook):
  1. Settings: Accelerator = GPU T4 x2, Internet = On.
  2. Upload your start picture and set START_IMAGE below to its path.
  3. Paste this whole file into one cell and run it.
  4. The clip is saved in /kaggle/working/ComfyUI/output/.

First run downloads about 36 GB of model files, so allow 15 to 25 minutes.
"""
import json, os, subprocess, sys, time, urllib.request, shutil

START_IMAGE = "/kaggle/input/start/start.png"      # your picture
PROMPT = "A hand picks up the product from the table and turns it slowly, natural daylight, handheld phone video"
WIDTH, HEIGHT = 480, 832                            # 9:16; raise to 720x1280 only if it fits
SECONDS = 5                                         # 16 frames per second
SEED = 21

ROOT = "/kaggle/working/ComfyUI"
REPO = "Comfy-Org/Wan_2.2_ComfyUI_Repackaged"
FILES = {  # file in the Hugging Face repo -> ComfyUI models folder
    "split_files/diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors": "diffusion_models",
    "split_files/diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors": "diffusion_models",
    "split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors": "loras",
    "split_files/loras/wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors": "loras",
    "split_files/vae/wan_2.1_vae.safetensors": "vae",
}
TEXT_ENCODER = ("Comfy-Org/Wan_2.1_ComfyUI_repackaged",
                "split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors")


def sh(cmd):
    print("$", cmd, flush=True)
    subprocess.run(cmd, shell=True, check=True)


# 1. ComfyUI
if not os.path.isdir(ROOT):
    sh(f"git clone -q --depth 1 https://github.com/comfyanonymous/ComfyUI.git {ROOT}")
    sh(f"{sys.executable} -m pip install -q -r {ROOT}/requirements.txt huggingface_hub")

# 2. Model files (skipped when already there)
from huggingface_hub import hf_hub_download


def fetch(repo, path, folder):
    dest = os.path.join(ROOT, "models", folder, os.path.basename(path))
    if not os.path.exists(dest):
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        got = hf_hub_download(repo, path, local_dir="/kaggle/working/hf")
        shutil.move(got, dest)
    return os.path.basename(dest)


for path, folder in FILES.items():
    fetch(REPO, path, folder)
fetch(TEXT_ENCODER[0], TEXT_ENCODER[1], "text_encoders")

# 3. Start picture
shutil.copy(START_IMAGE, os.path.join(ROOT, "input", "start.png"))

# 4. Start ComfyUI in the background and wait until it answers
server = subprocess.Popen([sys.executable, "main.py", "--lowvram", "--port", "8188"], cwd=ROOT)
for _ in range(120):
    try:
        urllib.request.urlopen("http://127.0.0.1:8188/system_stats", timeout=2)
        break
    except Exception:
        time.sleep(2)
else:
    raise SystemExit("ComfyUI did not start")

# 5. The workflow: high-noise model for steps 0-2, low-noise model for steps 2-4
NEG = ("色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，最差质量，低质量，"
       "JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，画得不好的脸部，畸形的，毁容的，形态畸形的肢体，"
       "手指融合，静止不动的画面，杂乱的背景，三条腿，背景人很多，倒着走")
wf = {
    "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors", "weight_dtype": "default"}},
    "2": {"class_type": "UNETLoader", "inputs": {"unet_name": "wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors", "weight_dtype": "default"}},
    "3": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": "wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors", "strength_model": 1.0}},
    "4": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["2", 0], "lora_name": "wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors", "strength_model": 1.0}},
    "5": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["3", 0], "shift": 5.0}},
    "6": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["4", 0], "shift": 5.0}},
    "7": {"class_type": "CLIPLoader", "inputs": {"clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "type": "wan", "device": "default"}},
    "8": {"class_type": "VAELoader", "inputs": {"vae_name": "wan_2.1_vae.safetensors"}},
    "9": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["7", 0], "text": PROMPT}},
    "10": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["7", 0], "text": NEG}},
    "11": {"class_type": "LoadImage", "inputs": {"image": "start.png"}},
    "12": {"class_type": "WanImageToVideo", "inputs": {"positive": ["9", 0], "negative": ["10", 0], "vae": ["8", 0],
                                                        "start_image": ["11", 0], "width": WIDTH, "height": HEIGHT,
                                                        "length": SECONDS * 16 + 1, "batch_size": 1}},
    "13": {"class_type": "KSamplerAdvanced", "inputs": {"model": ["5", 0], "positive": ["12", 0], "negative": ["12", 1], "latent_image": ["12", 2],
                                                         "add_noise": "enable", "noise_seed": SEED, "steps": 4, "cfg": 1.0,
                                                         "sampler_name": "euler", "scheduler": "simple",
                                                         "start_at_step": 0, "end_at_step": 2, "return_with_leftover_noise": "enable"}},
    "14": {"class_type": "KSamplerAdvanced", "inputs": {"model": ["6", 0], "positive": ["12", 0], "negative": ["12", 1], "latent_image": ["13", 0],
                                                         "add_noise": "disable", "noise_seed": SEED, "steps": 4, "cfg": 1.0,
                                                         "sampler_name": "euler", "scheduler": "simple",
                                                         "start_at_step": 2, "end_at_step": 10000, "return_with_leftover_noise": "disable"}},
    "15": {"class_type": "VAEDecode", "inputs": {"samples": ["14", 0], "vae": ["8", 0]}},
    "16": {"class_type": "CreateVideo", "inputs": {"images": ["15", 0], "fps": 16}},
    "17": {"class_type": "SaveVideo", "inputs": {"video": ["16", 0], "filename_prefix": "wan22_clip", "format": "auto", "codec": "auto"}},
}

# 6. Queue it and wait for the result
req = urllib.request.Request("http://127.0.0.1:8188/prompt", data=json.dumps({"prompt": wf}).encode(),
                             headers={"Content-Type": "application/json"})
pid = json.load(urllib.request.urlopen(req))["prompt_id"]
print("queued", pid, flush=True)
while True:
    hist = json.load(urllib.request.urlopen(f"http://127.0.0.1:8188/history/{pid}"))
    if pid in hist:
        status = hist[pid].get("status", {})
        print("finished:", status.get("status_str"))
        print(json.dumps(hist[pid].get("outputs", {}), indent=1)[:800])
        break
    if server.poll() is not None:
        raise SystemExit("ComfyUI stopped, most likely out of memory. Lower WIDTH/HEIGHT or SECONDS and run again.")
    time.sleep(10)
server.terminate()
print("clips are in", os.path.join(ROOT, "output"))
