# ==============================================================================
# OmniAgent Observability & Telemetry Subsystem (Prometheus & Structured Metrics)
# Zero external dependencies (uses standard library resource & time)
# ==============================================================================
import time
import os
import resource
from datetime import datetime, timezone
from typing import Dict, Any

class MetricsCollector:
    def __init__(self):
        self.start_time = time.time()
        self.request_counts: Dict[str, int] = {}
        self.error_counts: Dict[str, int] = {}
        self.total_requests = 0

    def record_request(self, method: str, path: str, status_code: int, duration_ms: float) -> None:
        self.total_requests += 1
        key = f"{method}_{status_code}"
        self.request_counts[key] = self.request_counts.get(key, 0) + 1
        if status_code >= 400:
            self.error_counts[key] = self.error_counts.get(key, 0) + 1

    def get_uptime_seconds(self) -> float:
        return round(time.time() - self.start_time, 2)

    def generate_prometheus_metrics(self) -> str:
        lines = [
            "# HELP omniagent_uptime_seconds OmniAgent process uptime in seconds",
            "# TYPE omniagent_uptime_seconds gauge",
            f"omniagent_uptime_seconds {self.get_uptime_seconds()}",
            "",
            "# HELP omniagent_http_requests_total Total HTTP requests processed by status code",
            "# TYPE omniagent_http_requests_total counter"
        ]
        
        if not self.request_counts:
            lines.append("omniagent_http_requests_total{status=\"200\"} 0")
        else:
            for key, count in self.request_counts.items():
                parts = key.split("_")
                method = parts[0] if len(parts) > 1 else "GET"
                status = parts[1] if len(parts) > 1 else "200"
                lines.append(f"omniagent_http_requests_total{{method=\"{method}\",status=\"{status}\"}} {count}")

        # Resident Set Size Memory usage via Linux standard library getrusage
        try:
            # ru_maxrss is in kilobytes on Linux
            rss_bytes = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
            lines.extend([
                "",
                "# HELP omniagent_memory_bytes Peak resident memory usage in bytes",
                "# TYPE omniagent_memory_bytes gauge",
                f"omniagent_memory_bytes{{type=\"rss\"}} {rss_bytes}"
            ])
        except Exception:
            pass

        return "\n".join(lines) + "\n"

metrics_collector = MetricsCollector()
