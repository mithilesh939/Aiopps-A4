import io
import json
import threading
import time
import uuid
import warnings
import zipfile
from pathlib import Path

import pandas as pd
import streamlit as st
import torch
from PIL import Image
from prometheus_client import (
    CollectorRegistry, Counter, Gauge, Histogram, Summary,
    ProcessCollector, PlatformCollector, GCCollector,
    start_http_server,
)
from transformers import BlipProcessor, BlipForConditionalGeneration

ROOT = Path(__file__).resolve().parents[1]
MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_ZIP_BYTES = 50 * 1024 * 1024
MAX_IMAGES = 20
Image.MAX_IMAGE_PIXELS = 20_000_000

st.set_page_config(page_title="Mithilesh | Image Captioning", layout="wide")


@st.cache_resource
def monitoring():
    registry = CollectorRegistry()
    ProcessCollector(registry=registry)
    PlatformCollector(registry=registry)
    GCCollector(registry=registry)

    metrics = {
        "images": Counter(
            "caption_images_total", "Image attempts by outcome",
            ["mode", "status", "client_slot"], registry=registry,
        ),
        "jobs": Counter(
            "caption_jobs_total", "Upload jobs by outcome",
            ["mode", "status"], registry=registry,
        ),
        "active": Gauge(
            "caption_active_jobs", "Jobs currently running or waiting",
            registry=registry,
        ),
        "latency": Histogram(
            "caption_image_duration_seconds",
            "Time to decode and caption an image, including queue time",
            ["mode"],
            buckets=(0.1, 0.5, 1, 2, 5, 10, 20, 40, 80, 160, float("inf")),
            registry=registry,
        ),
        "inference": Summary(
            "caption_inference_seconds", "Model generation duration",
            ["mode"], registry=registry,
        ),
        "ready": Gauge(
            "caption_model_ready", "One when the model is loaded",
            registry=registry,
        ),
        "weights": Gauge(
            "caption_model_weight_bytes", "Model parameter storage in bytes",
            registry=registry,
        ),
    }

    # Separate registry and port for Mithilesh's application.
    # Retain the server objects for the lifetime of this cached resource.
    metrics["server"] = start_http_server(
        8002, addr="127.0.0.1", registry=registry
    )
    return metrics


@st.cache_resource
def load_model():
    torch.set_num_threads(2)
    manifest = json.loads(
        (ROOT / "model_manifest.json").read_text(encoding="utf-8")
    )
    options = {
        "revision": manifest["revision"],
        "cache_dir": str(ROOT / ".cache" / "huggingface" / "hub"),
        "local_files_only": True,
    }
    processor = BlipProcessor.from_pretrained(
        manifest["model_id"], **options
    )
    model = BlipForConditionalGeneration.from_pretrained(
        manifest["model_id"], **options
    ).to("cpu")
    model.eval()
    return processor, model, threading.Lock()


def caption_image(data, mode, slot):
    started = time.perf_counter()
    status = "error"
    try:
        if len(data) > MAX_IMAGE_BYTES:
            raise ValueError("Image exceeds the 8 MiB limit")

        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as source:
                source.load()
                image = source.convert("RGB")

        # Serialize inference to limit CPU and memory pressure.
        with model_lock:
            inputs = processor(images=image, return_tensors="pt")
            inference_started = time.perf_counter()
            try:
                with torch.inference_mode():
                    output = model.generate(**inputs, max_new_tokens=40)
            finally:
                metrics["inference"].labels(mode).observe(
                    time.perf_counter() - inference_started
                )
            caption = processor.decode(
                output[0], skip_special_tokens=True
            ).strip()

        if not caption:
            raise ValueError("Model returned an empty caption")
        status = "success"
        return caption
    finally:
        metrics["images"].labels(mode, status, slot).inc()
        metrics["latency"].labels(mode).observe(
            time.perf_counter() - started
        )


def read_zip(upload):
    if upload.size > MAX_ZIP_BYTES:
        raise ValueError("ZIP exceeds the 50 MiB limit")

    supported = {".jpg", ".jpeg", ".png", ".webp"}
    images = []
    with zipfile.ZipFile(upload) as archive:
        entries = [
            entry for entry in archive.infolist()
            if not entry.is_dir()
            and Path(entry.filename).suffix.lower() in supported
            and "__MACOSX" not in Path(entry.filename).parts
        ]
        if not entries:
            raise ValueError("ZIP contains no supported images")
        if len(entries) > MAX_IMAGES:
            raise ValueError("ZIP must contain at most 20 images")
        if any(entry.file_size > MAX_IMAGE_BYTES for entry in entries):
            raise ValueError("A ZIP image exceeds the 8 MiB limit")

        # Read in memory; never extract uploaded paths onto disk.
        for entry in entries:
            with archive.open(entry) as stream:
                data = stream.read(MAX_IMAGE_BYTES + 1)
            if len(data) > MAX_IMAGE_BYTES:
                raise ValueError("A ZIP image exceeds the 8 MiB limit")
            images.append((entry.filename, data))
    return images


st.title("Image Captioning")
st.caption("Mithilesh's CPU application with Prometheus instrumentation.")

try:
    metrics = monitoring()
except OSError as error:
    st.error(f"Cannot start metrics on port 8002: {error}")
    st.stop()

try:
    with st.spinner("Loading the local captioning model..."):
        processor, model, model_lock = load_model()
    metrics["ready"].set(1)
    metrics["weights"].set(
        sum(p.numel() * p.element_size() for p in model.parameters())
    )
except Exception as error:
    metrics["ready"].set(0)
    st.error(f"Model loading failed: {error}")
    st.stop()

if "client_slot" not in st.session_state:
    # A bounded session bucket avoids unlimited metric label cardinality.
    st.session_state.client_slot = str(uuid.uuid4().int % 32)

st.sidebar.success("CPU model ready")
st.sidebar.code("Metrics: http://127.0.0.1:8002/metrics")
st.sidebar.caption("Limits: 20 ZIP images; 8 MiB per image; 50 MiB per ZIP.")

mode = st.radio("Upload mode", ["Single", "Bulk"], horizontal=True)
mode_label = mode.lower()
uploaded = st.file_uploader(
    "Choose an image" if mode == "Single" else "Choose a ZIP of images",
    type=["jpg", "jpeg", "png", "webp"] if mode == "Single" else ["zip"],
)

if st.button("Generate captions", disabled=uploaded is None):
    metrics["active"].inc()
    job_status = "error"
    try:
        if mode == "Single":
            if uploaded.size > MAX_IMAGE_BYTES:
                raise ValueError("Image exceeds the 8 MiB limit")
            items = [(uploaded.name, uploaded.getvalue())]
        else:
            items = read_zip(uploaded)

        results = []
        progress = st.progress(0)
        for index, (name, data) in enumerate(items):
            try:
                caption = caption_image(
                    data, mode_label, st.session_state.client_slot
                )
                results.append({
                    "file": name, "caption": caption, "status": "success"
                })
            except Exception as error:
                results.append({
                    "file": name, "caption": str(error), "status": "error"
                })
            progress.progress((index + 1) / len(items))

        successes = sum(row["status"] == "success" for row in results)
        job_status = (
            "success" if successes == len(results)
            else "partial" if successes else "error"
        )
        st.info(f"Captioned {successes} of {len(results)} images.")
        if mode == "Single" and successes:
            st.image(items[0][1], width=400)
            st.write(results[0]["caption"])

        frame = pd.DataFrame(results)
        st.dataframe(frame, hide_index=True, use_container_width=True)
        st.session_state["results_csv"] = frame.to_csv(index=False)

    except Exception as error:
        st.error(f"Upload failed: {error}")
    finally:
        metrics["jobs"].labels(mode_label, job_status).inc()
        metrics["active"].dec()

if "results_csv" in st.session_state:
    st.download_button(
        "Download latest results",
        st.session_state["results_csv"],
        file_name="captions.csv",
        mime="text/csv",
    )
