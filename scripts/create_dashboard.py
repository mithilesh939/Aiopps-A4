import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = (
    ROOT / "monitoring/grafana/provisioning/dashboards/json"
    / "mithilesh-captioning.json"
)
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

# AI attribution — prompt used:
# "Create PromQL for a CPU image-captioning dashboard using the metrics in
# app/main.py. Scope application queries to job=mithilesh-caption and system
# queries to job=mithilesh-node. Show health, throughput, latency, session
# buckets, CPU, memory and disk. Explain every query and use a 5s refresh."
ATTRIBUTION = (
    "\n\nAI prompt: Create scoped PromQL for CPU image-captioning health, "
    "throughput, latency, session buckets, CPU, memory and disk; "
    "explain every query and use a 5s refresh."
)

APP = 'job="mithilesh-caption"'
NODE = 'job="mithilesh-node"'
SOURCE = {"type": "prometheus", "uid": "mithilesh-prometheus"}
panels = []


def add(title, expr, unit, story, kind="timeseries", legend="{{mode}}"):
    index = len(panels)
    if index < 4:
        position = {"x": index * 6, "y": 0, "w": 6, "h": 4}
    else:
        offset = index - 4
        position = {
            "x": (offset % 2) * 12,
            "y": 4 + (offset // 2) * 8,
            "w": 12,
            "h": 8,
        }

    defaults = {
        "unit": unit,
        "decimals": 2,
        "color": {"mode": "palette-classic"},
        "thresholds": {
            "mode": "absolute",
            "steps": [{"color": "blue", "value": None}],
        },
    }

    if kind == "timeseries":
        defaults["custom"] = {
            "drawStyle": "line",
            "lineWidth": 2,
            "fillOpacity": 5,
            "showPoints": "always",
            "pointSize": 3,
            "spanNulls": False,
            "axisLabel": title,
            "axisPlacement": "auto",
            "scaleDistribution": {"type": "linear"},
        }
        options = {
            "legend": {
                "displayMode": "list",
                "placement": "bottom",
                "showLegend": True,
            },
            "tooltip": {"mode": "multi", "sort": "desc"},
        }
    else:
        options = {
            "reduceOptions": {
                "calcs": ["lastNotNull"],
                "fields": "",
                "values": False,
            },
            "colorMode": "value",
            "graphMode": "none",
            "textMode": "auto",
        }

    panel = {
        "id": index + 1,
        "title": title,
        "description": story + "\n\nPromQL: " + expr + ATTRIBUTION,
        "type": kind,
        "datasource": SOURCE,
        "gridPos": position,
        "fieldConfig": {
            "defaults": defaults,
            "overrides": [
                {
                    "matcher": {"id": "byName", "options": name},
                    "properties": [{
                        "id": "color",
                        "value": {"mode": "fixed", "fixedColor": color},
                    }],
                }
                for name, color in [
                    ("single", "#0072B2"),
                    ("bulk", "#E69F00"),
                ]
            ],
        },
        "options": options,
        "targets": [{
            "refId": "A",
            "expr": expr,
            "legendFormat": legend,
            "range": kind == "timeseries",
            "instant": kind == "stat",
        }],
    }
    if title in {"Metrics endpoint reachable", "Model ready"}:
        defaults["decimals"] = 0
        defaults["mappings"] = [{
            "type": "value",
            "options": {
                "0": {"text": "DOWN", "color": "orange"},
                "1": {"text": "UP", "color": "blue"},
            },
        }]
    panels.append(panel)


add(
    "Metrics endpoint reachable", f"up{{{APP}}}", "none",
    "Latest scrape: 1 means Prometheus can reach the metrics endpoint. "
    "This is not an end-to-end captioning test.", "stat",
)
add(
    "Model ready", f"caption_model_ready{{{APP}}}", "none",
    "1 means the application loaded its CPU captioning model.", "stat",
)
add(
    "Successful image attempts",
    f'sum(caption_images_total{{{APP},status="success"}}) or vector(0)',
    "none", "Successful attempts since the current app process started. "
    "Reprocessing an image counts again.", "stat",
)
add(
    "Active jobs", f"caption_active_jobs{{{APP}}}", "none",
    "Current jobs, including jobs waiting for the inference lock.", "stat",
)
add(
    "Successful throughput",
    f'sum by (mode) (rate(caption_images_total{{{APP},status="success"}}[1m]))',
    "ops", "Successful images per second, averaged over one minute.",
)
add(
    "Mean image latency",
    f"sum by (mode) (rate(caption_image_duration_seconds_sum{{{APP}}}[1m]))"
    f" / sum by (mode) (rate(caption_image_duration_seconds_count{{{APP}}}[1m]))",
    "s", "Duration sum divided by attempt count. Includes decoding, "
    "queue time and caption generation; includes failed attempts.",
)
add(
    "P95 image latency",
    "histogram_quantile(0.95, "
    f"sum by (le, mode) (rate(caption_image_duration_seconds_bucket{{{APP}}}[1m])))",
    "s", "Estimated 95th-percentile duration from histogram buckets. "
    "An estimate, especially with few images.",
)
add(
    "Mean model generation time",
    f"sum by (mode) (rate(caption_inference_seconds_sum{{{APP}}}[1m]))"
    f" / sum by (mode) (rate(caption_inference_seconds_count{{{APP}}}[1m]))",
    "s", "Summary sum divided by count. Measures model.generate only; "
    "excludes queueing, image decoding and input preprocessing.",
)
add(
    "Image attempts by outcome",
    f"sum by (mode, status) (caption_images_total{{{APP}}})",
    "none", "Cumulative successes and errors since app startup.",
    legend="{{mode}} / {{status}}",
)
add(
    "Upload jobs by outcome",
    f"sum by (mode, status) (caption_jobs_total{{{APP}}})",
    "none", "One job per submitted upload. A bulk upload can be partial.",
    legend="{{mode}} / {{status}}",
)
add(
    "Ubuntu VM CPU utilization",
    f'100 * (1 - avg(rate(node_cpu_seconds_total{{{NODE},mode="idle"}}[1m])))',
    "percent", "Average busy CPU percentage across all VM CPU cores. "
    "Includes every process in the VM.", legend="VM CPU",
)
add(
    "Ubuntu VM RAM utilization",
    f"100 * (1 - node_memory_MemAvailable_bytes{{{NODE}}}"
    f" / node_memory_MemTotal_bytes{{{NODE}}})",
    "percent", "Used RAM percentage based on available memory. "
    "Includes every process in the VM.", legend="VM RAM",
)
add(
    "Application resident memory",
    f"process_resident_memory_bytes{{{APP}}}",
    "bytes", "Physical memory occupied by Mithilesh's application process.",
    legend="App resident memory",
)
add(
    "Application CPU usage",
    f"rate(process_cpu_seconds_total{{{APP}}}[1m])",
    "none", "CPU seconds per wall-clock second: 1 means one fully used "
    "CPU core; values can exceed 1.", legend="CPU cores used",
)
add(
    "Ubuntu VM root disk utilization",
    f'100 * (1 - node_filesystem_avail_bytes{{{NODE},mountpoint="/",fstype!="rootfs"}}'
    f' / node_filesystem_size_bytes{{{NODE},mountpoint="/",fstype!="rootfs"}})',
    "percent", "Root filesystem usage based on space available to "
    "unprivileged users.", legend="{{device}}",
)
add(
    "Attempts by client bucket",
    f"sum by (client_slot) (caption_images_total{{{APP}}})",
    "none", "Sessions are hashed into 32 buckets to bound label count. "
    "A bucket can contain multiple sessions; it is not a unique user.",
    legend="Bucket {{client_slot}}",
)

dashboard = {
    "id": None,
    "uid": "mithilesh-captioning",
    "title": "Mithilesh — CPU Captioning Observability",
    "description": "Application health, workload and correlated VM resources. "
                   "Time-series use linear scales. VM metrics include other workloads.",
    "tags": ["DA3408", "Mithilesh", "CPU", "captioning"],
    "schemaVersion": 39,
    "version": 1,
    "editable": False,
    "timezone": "browser",
    "refresh": "5s",
    "time": {"from": "now-15m", "to": "now"},
    "panels": panels,
}
OUTPUT.write_text(json.dumps(dashboard, indent=2) + "\n", encoding="utf-8")
print("Created:", OUTPUT)
print("Panels:", len(panels))
print("Refresh:", dashboard["refresh"])
