# OmniAgent: Production Observability & Telemetry Architecture

## 1. Executive Summary & Telemetry Philosophy
In a 24/7 mission-critical Personal and Engineering AI Operating System, complete operational visibility is mandatory. OmniAgent follows three observability pillars:
1. **Zero Silent Failures**: Every error, circuit break, and failed background job is captured with full contextual metadata.
2. **Distributed Trace Correlation**: Every HTTP request, Telegram webhook, and background worker task carries an `X-Correlation-ID` header for end-to-end auditability.
3. **Native Prometheus Compatibility**: Industry-standard exposition format served at `/metrics` for seamless integration with Grafana, Prometheus, or Datadog.

---

## 2. Telemetry Middleware & Context Flow

```
   HTTP Client / Webhook
            │
            ▼
┌───────────────────────────────────────┐
│     telemetry_middleware (FastAPI)    │
│  - Mint or preserve X-Correlation-ID  │
│  - High-resolution wall-clock timer   │
└───────────────────┬───────────────────┘
                    │
                    ▼
┌───────────────────────────────────────┐
│          Route Execution              │
│    (ReAct, Personal, Engineering)     │
└───────────────────┬───────────────────┘
                    │
                    ▼
┌───────────────────────────────────────┐
│      Response Headers & Recording     │
│  - Set X-Correlation-ID               │
│  - Set X-Process-Time                 │
│  - Record MetricsCollector counters   │
└───────────────────────────────────────┘
```

---

## 3. Metrics Exposition Catalog (`/metrics`)
The metrics endpoint serves Prometheus text format (`version=0.0.4`):

| Metric Name | Type | Description |
|---|---|---|
| `omniagent_uptime_seconds` | Gauge | Total process uptime in seconds |
| `omniagent_http_requests_total` | Counter | Cumulative requests labeled by `method` and `status` |
| `omniagent_memory_bytes` | Gauge | Peak Resident Set Size (`rss`) memory in bytes |
| `omniagent_jobs_total` | Gauge | Backlog and completed jobs in the durable queue |
| `omniagent_active_agents` | Gauge | Number of active agents registered in the cluster |

---

## 4. Deep Subsystem Health Checking (`/api/health`)
Rather than a superficial `200 OK`, `/api/health` performs multi-point readiness probes:
- **Database Engine**: Verifies connection pool liveness and executes a lightweight read query.
- **Job Queue**: Inspects the state of queued, running, and failed jobs.
- **Telegram Polling Gateway**: Asserts active event loop polling against the Telegram Bot API.
- **LLM Readiness**: Confirms configured provider keys (Gemini, Groq, OpenRouter, Ollama).

Status is reported as `"healthy"` or `"degraded"`.

---

## 5. Recommended Production Alerting Rules

```yaml
groups:
  - name: omniagent-alerts
    rules:
      - alert: OmniAgentHighHttpErrorRate
        expr: rate(omniagent_http_requests_total{status=~"5.."}[5m]) > 0.05
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "High HTTP 5xx error rate on OmniAgent"

      - alert: OmniAgentHighMemoryUsage
        expr: omniagent_memory_bytes{type="rss"} > 500000000 # 500 MB
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "OmniAgent RSS memory exceeded threshold"
```
