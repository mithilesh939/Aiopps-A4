# AI Use Disclosure


I used ChatGPT as an assistant while working on this assignment. It
helped me plan the application, draft and revise parts of the Python
code and monitoring configuration, develop PromQL queries, troubleshoot
errors, and improve the README.

I carried out the project setup and evaluation on my Ubuntu VM. I
created the separate repository and Python environment, installed the
dependencies, downloaded and tested the CPU image-captioning model,
and ran the application. I tested single-image uploads and a ZIP
containing 23 images, checked the displayed results, and exported the
CSV files.

I also ran and checked the monitoring stack. I verified the application
metrics endpoint and Prometheus targets, inspected the Grafana panels
while processing images, and tested alert firing and resolution through
the local alert receiver. I reviewed the results and documented the
limits I observed, including repeated words in some captions. A
`success` status confirms processing, not caption accuracy.

I reviewed the AI-assisted material as I integrated and tested it. Throughput is
calculated from a counter's rate; mean duration is total duration
divided by the number of observations; and P95 is estimated from
histogram buckets.

The prompts used for AI-assisted dashboard queries are recorded in
`scripts/create_dashboard.py`. Attribution for AI-assisted alert
queries is included in `monitoring/prometheus/alerts.yml`.
EOF

### AI attribution for queries

ChatGPT assisted with some PromQL queries. The prompt used for the Grafana
dashboard is commented in `scripts/create_dashboard.py`, which generates
the dashboard JSON. The generated panel descriptions also include the
query and its AI attribution.

The prompts used for alert queries are commented beside the rules in
`monitoring/prometheus/alerts.yml`. My overall use of AI is described
in `AI_DISCLOSURE.md`.

During evaluation, I will manually explain how the metrics and PromQL
calculations work, including throughput, mean latency, P95 latency,
CPU usage, and memory usage.
