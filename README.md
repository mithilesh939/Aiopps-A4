# DA3408 A4 — CPU Image Captioning and Observability

Mithilesh's application generates captions using
Salesforce/blip-image-captioning-base on CPU.

Features: single-image uploads, ZIP batches, CSV export, Prometheus
instrumentation, node_exporter, Grafana dashboards and local alert delivery.

## Requirements

Tested on Ubuntu with Python 3.14.8 and Docker Compose.
Internet is required for initial package, Docker-image and model downloads.
Captioning runs locally after the model is downloaded.

## Setup

Clone the repository and enter its root directory.
Run these commands using Python 3.14:

    python3.14 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python scripts/setup_model.py
    python scripts/create_dashboard.py

If Python 3.14 has a different executable name, use that executable.
model_manifest.json records the model revision used by setup and inference.
Model weights and the virtual environment are excluded from Git.

## Run using three terminals

Run each command from the repository root.

Terminal 1 — Streamlit application:

    bash scripts/run_app.sh

Terminal 2 — Docker monitoring stack:

    bash scripts/monitoring.sh
    bash scripts/monitoring.sh ps

Terminal 3 — local alert receiver:

    bash scripts/run_receiver.sh

Open Streamlit in a browser to initialize the model and metrics endpoint.
Leave the application and receiver terminals running.

## Service addresses

| Service | Address |
|---|---|
| Streamlit | http://127.0.0.1:8502 |
| Application metrics | http://127.0.0.1:8002/metrics |
| Prometheus targets | http://127.0.0.1:9091/targets |
| Grafana | http://127.0.0.1:3001 |
| Dashboard | http://127.0.0.1:3001/d/mithilesh-captioning |
| Node exporter | http://127.0.0.1:9101/metrics |
| Alertmanager | http://127.0.0.1:9094 |

The webhook receiver listens on 127.0.0.1:8012.
Grafana initially uses admin/admin and requests a password change.

## Usage

Single mode accepts JPEG, PNG and WebP files.
Bulk mode accepts a ZIP containing up to 20 supported images.
Select Generate captions, then download the results CSV.

Limits: 8 MiB per image and 50 MiB per ZIP.
Pillow checks large decoded images for decompression-bomb conditions.
ZIP files are read in memory without extracting uploaded paths.
Invalid images produce error results while other batch images continue.

Inference uses CPU, two PyTorch threads and a shared inference lock.
Captions are predictions and may contain incorrect descriptions.

## Files

- app/main.py: application, upload handling and instrumentation.
- scripts/setup_model.py: model download and inference check.
- scripts/create_dashboard.py: dashboard generator.
- scripts/alert_receiver.py: local webhook notification receiver.
- scripts/run_app.sh: application launcher.
- scripts/run_receiver.sh: receiver launcher.
- scripts/monitoring.sh: Compose wrapper using both configuration files.
- monitoring/prometheus/: scrape configuration and alert rules.
- monitoring/alertmanager/: alert routing configuration.
- monitoring/grafana/provisioning/: datasource and dashboard configuration.
- requirements.txt: installation instructions for pip.
- requirements.lock.txt: captured package versions.
- model_manifest.json: model identifier and revision.
- captions.csv: example caption results.

Dashboard JSON:
monitoring/grafana/provisioning/dashboards/json/mithilesh-captioning.json

## Metrics and calculations

Counters:
- caption_images_total: image attempts by mode, status and client_slot.
- caption_jobs_total: upload jobs by mode and status.

Gauges:
- caption_active_jobs: current jobs, including inference queueing.
- caption_model_ready: model loaded status.
- caption_model_weight_bytes: parameter storage size.

Histogram:
- caption_image_duration_seconds: image decoding, queueing and generation.

Summary:
- caption_inference_seconds: model.generate duration only.
- The Summary exports _sum and _count; counters provide _total series.

Automatic process metrics provide resident memory and CPU time.
Client sessions map to 32 bounded buckets; buckets are not unique users.

Throughput is a counter rate summed by mode.
Mean duration is duration-sum rate divided by observation-count rate.
For example, 12 seconds across 3 observations gives 4 seconds per image.
P95 is estimated from histogram buckets using histogram_quantile.
VM CPU utilization is 100 times one minus average idle CPU fraction.
VM RAM utilization is 100 times one minus available RAM / total RAM.
Application CPU usage of 1 represents one fully occupied CPU core.

## Dashboard

The dashboard contains 16 panels with a 5-second refresh.
It shows health, throughput, latency, outcomes, client buckets,
application memory/CPU, and VM CPU/RAM/disk.

Time-series use linear scales, units, legends and point markers.
Panel descriptions explain queries, interpretation and limitations.
Single and bulk latency/throughput use blue and orange.
VM metrics include every workload running in the Ubuntu VM.

Latency panels can show gaps when no observations occur in their
one-minute calculation window. P95 is approximate with small samples.

## Alerting and verification

Prometheus sends alerts to Alertmanager, which delivers notifications
to the local webhook receiver. Notifications are saved in
outputs/alerts.jsonl.

Rules:
- Caption metrics endpoint unavailable for 30 seconds.
- Model reports not ready for 30 seconds.
- VM available memory below 10% for 2 minutes.

Outage test:
1. Keep monitoring and the receiver running.
2. Stop only this application's process with Ctrl+C in Terminal 1.
3. Wait approximately 45–60 seconds for FIRING.
4. Restart using bash scripts/run_app.sh.
5. Open the app and wait for CPU model ready.
6. Confirm RESOLVED in Terminal 3.

## Stop

Press Ctrl+C in Terminal 1 and Terminal 3.
In Terminal 2, stop this project's monitoring containers with:

    bash scripts/monitoring.sh stop

Project-specific Docker volumes retain monitoring data.
Do not run global Docker cleanup commands on a shared machine.

## AI attribution

ChatGPT assisted with code, configuration, PromQL, debugging and documentation.
Dashboard query prompts are recorded in scripts/create_dashboard.py and
panel descriptions. Alert query prompts are commented in alerts.yml.
The student must understand and explain metric calculations during evaluation.

## Submission

Keep the repository private until the submission deadline.
Make it public only after the deadline as instructed.
Provide an evaluator-accessible 2–5 minute demo video.
Include approximately one minute of the dashboard at 5-second refresh.
Submit the repository URL through the assignment Google Form.
