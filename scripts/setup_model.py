import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache" / "huggingface"

os.environ["HF_HOME"] = str(CACHE)
os.environ["HF_HUB_CACHE"] = str(CACHE / "hub")

import torch
from huggingface_hub import HfApi, snapshot_download
from PIL import Image
from transformers import BlipProcessor, BlipForConditionalGeneration

torch.set_num_threads(2)

MODEL_ID = "Salesforce/blip-image-captioning-base"

print("Checking model revision...", flush=True)
manifest_path = ROOT / "model_manifest.json"
existing = (
    json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest_path.exists() else {}
)
if existing and existing.get("model_id") != MODEL_ID:
    raise ValueError("Recorded model ID does not match MODEL_ID")
info = HfApi().model_info(
    MODEL_ID, revision=existing.get("revision") or "main"
)
revision = info.sha
files = [item.rfilename for item in info.siblings]

# Download one PyTorch weight format, preferring safetensors.
if any(name.endswith(".safetensors") for name in files):
    weight_patterns = ["*.safetensors"]
else:
    weight_patterns = ["pytorch_model*.bin"]

print("Downloading model into this project's cache...", flush=True)
model_path = snapshot_download(
    repo_id=MODEL_ID,
    revision=revision,
    cache_dir=str(CACHE / "hub"),
    allow_patterns=["*.json", "*.txt", "*.model", *weight_patterns],
)

print("Loading processor and CPU model...", flush=True)
processor = BlipProcessor.from_pretrained(
    model_path, local_files_only=True
)
model = BlipForConditionalGeneration.from_pretrained(
    model_path, local_files_only=True
).to("cpu")
model.eval()

# A plain image checks that inference executes successfully.
# Caption quality will be checked later using real photographs.
image = Image.new("RGB", (384, 384), color="lightblue")
inputs = processor(images=image, return_tensors="pt")

print("Running inference check...", flush=True)
with torch.inference_mode():
    generated = model.generate(**inputs, max_new_tokens=30)

caption = processor.decode(generated[0], skip_special_tokens=True)
if not caption.strip():
    raise RuntimeError("Inference returned an empty caption")

manifest = {
    "model_id": MODEL_ID,
    "revision": revision,
    "device": "cpu",
}

(ROOT / "model_manifest.json").write_text(
    json.dumps(manifest, indent=2) + "\n",
    encoding="utf-8",
)

print("Caption:", caption)
print("Model revision:", revision)
print("MODEL SETUP: PASS")
