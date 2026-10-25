# AI Use Disclosure

I used ChatGPT as a development assistant for this assignment. It helped
me plan the implementation, draft and improve Python code, write Docker
and monitoring configuration, develop PromQL queries, troubleshoot
errors, and improve the documentation. I reviewed and tested the
resulting work in my own Ubuntu environment.

My work included setting up the separate project environment,
installing and checking the CPU-only dependencies, downloading and
testing the BLIP model, running the Streamlit application, and testing
both single-image and ZIP uploads. I also ran the Prometheus,
node_exporter, Grafana, and Alertmanager services, checked their
endpoints, inspected the dashboard, and tested alert firing and
resolution. I prepared a 23-image ZIP example and checked the exported
caption results.

I understand what the main metrics represent. Counters record totals,
gauges show current values, the histogram groups processing durations
into buckets, and the Summary provides inference-time sum and count.
Throughput is calculated from the rate of a counter. Mean duration is
the duration sum divided by the number of observations. P95 is an
estimate based on histogram buckets. I can explain these calculations
and the dashboard during evaluation.

AI assistance did not replace verification. I checked the application,
metrics endpoints, monitoring targets, exported CSV files, and alert
notifications by running them. The 23-image export shows that all 23
images were processed successfully; it does not establish caption
accuracy. Some generated captions contain repeated words, and I have
documented that limitation.

Prompts associated with generated dashboard queries are recorded in
`scripts/create_dashboard.py`, and prompt attribution for alert
queries is included in `monitoring/prometheus/alerts.yml`.
