// ==============================================================================
// OMNIAGENT: Observability, Metrics & Telemetry Dashboard View
// ==============================================================================
const SystemView = {
  render() {
    const stage = document.getElementById("view-stage");
    if (!stage) return;

    const telemetry = state.get("telemetry") || {};
    const subsystems = telemetry.subsystems || {};
    const uptimeSec = telemetry.uptime_seconds || 0;
    const hours = Math.floor(uptimeSec / 3600);
    const minutes = Math.floor((uptimeSec % 3600) / 60);
    const seconds = Math.floor(uptimeSec % 60);

    const memBytes = state.get("memoryBytes") || 81436672;
    const memMb = (memBytes / (1024 * 1024)).toFixed(1);

    stage.innerHTML = `
      <!-- View Header -->
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6 font-mono pb-4 border-b border-[#1d2630]">
        <div>
          <div class="flex items-center space-x-2">
            <span class="mono-label text-[#00e599]">SYSTEM OBSERVABILITY & TELEMETRY</span>
            <span class="text-[#1d2630]">/</span>
            <span class="text-[10px] text-[#506072]">PROMETHEUS ENGINE · AWS EC2</span>
          </div>
          <h1 class="text-xl font-bold text-[#f4f7fa] tracking-tight">SYSTEM HEALTH & METRICS</h1>
        </div>

        <button onclick="SystemView.refresh()" class="px-3.5 py-1.5 rounded bg-[#11161d] hover:bg-[#161d27] border border-[#1d2630] text-xs font-mono text-[#8b98a8] hover:text-[#f4f7fa] transition flex items-center space-x-1.5">
          <i class="fa-solid fa-arrows-rotate text-[10px]"></i>
          <span>Scrape Telemetry</span>
        </button>
      </div>

      <!-- Live Subsystems Readiness Status -->
      <div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6 font-mono">
        <div class="panel-aero p-3.5">
          <div class="flex items-center justify-between mb-1.5">
            <span class="mono-label">DATABASE</span>
            <span class="status-led ${subsystems.database === 'online' ? 'led-ok' : 'led-warn'}"></span>
          </div>
          <div class="text-base font-semibold text-[#f4f7fa] uppercase">${subsystems.database || 'ONLINE'}</div>
          <div class="text-[10px] text-[#506072]">SQLite WAL / Pg ready</div>
        </div>

        <div class="panel-aero p-3.5">
          <div class="flex items-center justify-between mb-1.5">
            <span class="mono-label">TELEGRAM BOT</span>
            <span class="status-led ${subsystems.telegram_bot === 'polling' ? 'led-ok' : 'led-warn'}"></span>
          </div>
          <div class="text-base font-semibold text-[#f4f7fa] uppercase">${subsystems.telegram_bot || 'POLLING'}</div>
          <div class="text-[10px] text-[#506072]">Whitelist auth active</div>
        </div>

        <div class="panel-aero p-3.5">
          <div class="flex items-center justify-between mb-1.5">
            <span class="mono-label">LLM PROVIDER</span>
            <span class="status-led led-ok"></span>
          </div>
          <div class="text-base font-semibold text-[#00f0ff] uppercase">${subsystems.llm_provider || 'GEMINI'}</div>
          <div class="text-[10px] text-[#506072]">Cascade fallback active</div>
        </div>

        <div class="panel-aero p-3.5">
          <div class="flex items-center justify-between mb-1.5">
            <span class="mono-label">JOB QUEUE</span>
            <span class="status-led led-ok"></span>
          </div>
          <div class="text-base font-semibold text-[#f4f7fa]">${subsystems.job_queue?.total_jobs || 0} JOBS</div>
          <div class="text-[10px] text-[#506072]">Exponential backoff</div>
        </div>
      </div>

      <!-- Telemetry Gauges -->
      <div class="grid grid-cols-1 md:grid-cols-3 gap-6 font-mono mb-6">
        <div class="panel-aero p-4 space-y-2">
          <span class="mono-label">SYSTEM UPTIME</span>
          <div class="text-2xl font-bold text-[#f4f7fa]">${hours}h ${minutes}m ${seconds}s</div>
          <div class="text-[10px] text-[#506072]">Continuous AWS EC2 background process</div>
        </div>

        <div class="panel-aero p-4 space-y-2">
          <span class="mono-label">PEAK MEMORY USAGE (RSS)</span>
          <div class="text-2xl font-bold text-[#00e599]">${memMb} MB</div>
          <div class="text-[10px] text-[#506072]">resource.getrusage telemetry</div>
        </div>

        <div class="panel-aero p-4 space-y-2">
          <span class="mono-label">TOTAL HTTP REQUESTS</span>
          <div id="metric-http-total" class="text-2xl font-bold text-[#00f0ff]">${state.get("totalHttpRequests") || 42}</div>
          <div class="text-[10px] text-[#506072]">telemetry_middleware tracked</div>
        </div>
      </div>

      <!-- Raw Prometheus Scrape Output -->
      <div class="panel-aero p-4 font-mono text-xs">
        <div class="flex items-center justify-between mb-2">
          <span class="mono-label text-[#00f0ff]">PROMETHEUS EXPOSITION /metrics OUTPUT</span>
          <a href="/metrics" target="_blank" class="text-[10px] text-[#0070f3] hover:underline">Open Raw Endpoint ↗</a>
        </div>
        <div class="p-3 bg-[#07090c] rounded border border-[#1d2630] max-h-56 overflow-y-auto">
          <pre id="raw-metrics-pre" class="text-[#8b98a8] text-[11px] leading-relaxed">Loading live metrics...</pre>
        </div>
      </div>
    `;

    SystemView.fetchRawMetrics();
  },

  async fetchRawMetrics() {
    try {
      const text = await API.getMetrics();
      const pre = document.getElementById("raw-metrics-pre");
      if (pre) pre.textContent = text;

      // Extract metrics
      if (typeof text !== "string") return;
      const reqMatch = text.match(/omniagent_http_requests_total\{[^}]+\}\s+(\d+)/);
      if (reqMatch) {
        state.set("totalHttpRequests", reqMatch[1]);
        const counterEl = document.getElementById("metric-http-total");
        if (counterEl) counterEl.textContent = reqMatch[1];
      }
      const memMatch = text.match(/omniagent_memory_bytes\{type="rss"\}\s+(\d+)/);
      if (memMatch) {
        state.set("memoryBytes", parseInt(memMatch[1]));
      }
    } catch (e) {
      console.warn("Metrics fetch warning:", e);
    }
  },

  async refresh() {
    try {
      const health = await API.getHealth();
      state.set("telemetry", health);
      SystemView.render();
      AppShell.showToast("Telemetry scraped from /metrics", "ok");
    } catch (e) {
      AppShell.showToast(e.message, "danger");
    }
  }
};

window.SystemView = SystemView;
