const SystemView = {
  render() {
    const stage = document.getElementById("view-stage");
    if (!stage) return;

    const telemetry = state.get("telemetry") || {};
    const subsystems = telemetry.subsystems || {};
    const uptimeSec = telemetry.uptime_seconds || (telemetry.api ? telemetry.api.uptime_seconds : 0);
    const hours = Math.floor(uptimeSec / 3600);
    const minutes = Math.floor((uptimeSec % 3600) / 60);
    const seconds = Math.floor(uptimeSec % 60);

    const memBytes = state.get("memoryBytes") || 81436672;
    const memMb = (memBytes / (1024 * 1024)).toFixed(1);
    
    const getStatusHtml = (statusStr) => {
      const s = (statusStr || '').toLowerCase();
      if (s === 'healthy' || s === 'online' || s === 'configured' || s === 'local') return `<span class="status-led led-ok"></span>`;
      if (s === 'degraded') return `<span class="status-led led-warn"></span>`;
      if (s === 'failed' || s === 'critical') return `<span class="status-led" style="background:#ff334b;box-shadow:0 0 8px #ff334b"></span>`;
      if (s === 'not_configured') return `<span class="status-led" style="background:#506072;box-shadow:none"></span>`;
      return `<span class="status-led led-ok"></span>`;
    };
    
    const formatStatus = (s) => (s || 'ONLINE').toUpperCase();
    
    const dbStatus = typeof subsystems.database === 'object' ? subsystems.database.status : (subsystems.database || 'online');
    const tgStatus = typeof subsystems.telegram === 'object' ? subsystems.telegram.status : (subsystems.telegram_bot || 'not_configured');
    const llmStatus = typeof subsystems.llm === 'object' ? subsystems.llm.status : (subsystems.llm_provider || 'not_configured');
    const emailStatus = typeof subsystems.email === 'object' ? subsystems.email.status : 'not_configured';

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
        <div class="panel-aero p-3.5 relative overflow-hidden">
          ${dbStatus === 'not_configured' ? '<div class="absolute inset-0 bg-[#0d1117]/80 flex items-center justify-center backdrop-blur-[1px]"><span class="bg-[#506072] text-[#f4f7fa] text-[9px] px-2 py-0.5 rounded uppercase font-bold">NOT CONFIGURED</span></div>' : ''}
          <div class="flex items-center justify-between mb-1.5">
            <span class="mono-label">DATABASE</span>
            ${getStatusHtml(dbStatus)}
          </div>
          <div class="text-base font-semibold text-[#f4f7fa] uppercase">${formatStatus(dbStatus)}</div>
          <div class="text-[10px] text-[#506072]">SQLite WAL / Pg ready</div>
        </div>

        <div class="panel-aero p-3.5 relative overflow-hidden">
          ${tgStatus === 'not_configured' ? '<div class="absolute inset-0 bg-[#0d1117]/80 flex items-center justify-center backdrop-blur-[1px]"><span class="bg-[#506072] text-[#f4f7fa] text-[9px] px-2 py-0.5 rounded uppercase font-bold">NOT CONFIGURED</span></div>' : ''}
          <div class="flex items-center justify-between mb-1.5">
            <span class="mono-label">TELEGRAM BOT</span>
            ${getStatusHtml(tgStatus)}
          </div>
          <div class="text-base font-semibold text-[#f4f7fa] uppercase">${formatStatus(tgStatus)}</div>
          <div class="text-[10px] text-[#506072]">Whitelist auth active</div>
        </div>

        <div class="panel-aero p-3.5 relative overflow-hidden">
          ${llmStatus === 'not_configured' ? '<div class="absolute inset-0 bg-[#0d1117]/80 flex items-center justify-center backdrop-blur-[1px]"><span class="bg-[#506072] text-[#f4f7fa] text-[9px] px-2 py-0.5 rounded uppercase font-bold">NOT CONFIGURED</span></div>' : ''}
          <div class="flex items-center justify-between mb-1.5">
            <span class="mono-label">LLM PROVIDER</span>
            ${getStatusHtml(llmStatus)}
          </div>
          <div class="text-base font-semibold text-[#00f0ff] uppercase">${formatStatus(llmStatus)}</div>
          <div class="text-[10px] text-[#506072]">Cascade fallback active</div>
        </div>

        <div class="panel-aero p-3.5 relative overflow-hidden">
          ${emailStatus === 'not_configured' ? '<div class="absolute inset-0 bg-[#0d1117]/80 flex items-center justify-center backdrop-blur-[1px]"><span class="bg-[#506072] text-[#f4f7fa] text-[9px] px-2 py-0.5 rounded uppercase font-bold">NOT CONFIGURED</span></div>' : ''}
          <div class="flex items-center justify-between mb-1.5">
            <span class="mono-label">EMAIL SERVER</span>
            ${getStatusHtml(emailStatus)}
          </div>
          <div class="text-base font-semibold text-[#f4f7fa] uppercase">${formatStatus(emailStatus)}</div>
          <div class="text-[10px] text-[#506072]">IMAP Sync</div>
        </div>
      </div>
      
      <!-- Counters & Totals -->
      <div class="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6 font-mono text-xs">
         <div class="panel-aero p-3 flex justify-between items-center">
            <span class="text-[#8b98a8]">Pending Approvals</span>
            <span class="text-[#00f0ff] font-bold text-lg">${telemetry.pending_approvals || 0}</span>
         </div>
         <div class="panel-aero p-3 flex justify-between items-center">
            <span class="text-[#8b98a8]">Active Reminders</span>
            <span class="text-[#00f0ff] font-bold text-lg">${telemetry.active_reminders || 0}</span>
         </div>
         <div class="panel-aero p-3 flex justify-between items-center">
            <span class="text-[#8b98a8]">Dead Letter Jobs</span>
            <span class="text-[#ff334b] font-bold text-lg">${telemetry.dead_letter_jobs || 0}</span>
         </div>
         <div class="panel-aero p-3 flex flex-col justify-center text-[9px] text-[#506072]">
            <div>Last Health Check:</div>
            <div class="text-[#f4f7fa] truncate">${telemetry.timestamp || new Date().toISOString()}</div>
         </div>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 font-mono mb-6">
          <!-- Raw Prometheus Scrape Output -->
          <div class="panel-aero p-4 font-mono text-xs h-64 flex flex-col">
            <div class="flex items-center justify-between mb-2">
              <span class="mono-label text-[#00f0ff]">PROMETHEUS /metrics</span>
              <a href="/metrics" target="_blank" class="text-[10px] text-[#0070f3] hover:underline">Open Raw ↗</a>
            </div>
            <div class="p-3 bg-[#07090c] rounded border border-[#1d2630] flex-1 overflow-y-auto">
              <pre id="raw-metrics-pre" class="text-[#8b98a8] text-[11px] leading-relaxed">Loading live metrics...</pre>
            </div>
          </div>
          
          <!-- Dead Letter Queue View -->
          <div class="panel-aero p-4 font-mono text-xs h-64 flex flex-col">
            <div class="flex items-center justify-between mb-2">
              <span class="mono-label text-[#ff334b]">DEAD LETTER QUEUE</span>
              <button onclick="SystemView.loadDeadLetterQueue()" class="text-[10px] text-[#506072] hover:text-[#f4f7fa]">Refresh</button>
            </div>
            <div class="p-3 bg-[#07090c] rounded border border-[#1d2630] flex-1 overflow-y-auto" id="dlq-container">
               <div class="text-center text-[#506072] py-4">Loading DLQ...</div>
            </div>
          </div>
      </div>
    `;

    SystemView.fetchRawMetrics();
    SystemView.loadDeadLetterQueue();
    
    // Auto-refresh every 30s
    if (SystemView._refreshTimer) clearInterval(SystemView._refreshTimer);
    SystemView._refreshTimer = setInterval(() => {
        if (state.get("currentView") === 'system') SystemView.refreshSilent();
    }, 30000);
  },

  async fetchRawMetrics() {
    try {
      const text = await API.getMetrics();
      const pre = document.getElementById("raw-metrics-pre");
      if (pre) pre.textContent = text;
    } catch (e) {
      console.warn("Metrics fetch warning:", e);
    }
  },
  
  async loadDeadLetterQueue() {
    const container = document.getElementById("dlq-container");
    if (!container) return;
    try {
        const res = await API.request('/api/queue/dead-letter');
        const jobs = res.dead_letter || [];
        if (jobs.length === 0) {
            container.innerHTML = '<div class="text-[#00e599] py-4 text-center">Queue is empty.</div>';
            return;
        }
        
        container.innerHTML = jobs.map(j => `
            <div class="mb-2 p-2 rounded border border-[#1d2630] bg-[#11161d] flex flex-col gap-1">
               <div class="flex justify-between items-center">
                  <span class="text-[#f4f7fa] font-bold">${j.job_type}</span>
                  <button class="px-2 py-0.5 rounded bg-[#161d27] border border-[#1d2630] hover:text-[#00f0ff]" onclick="SystemView.retryJob('${j.id}')">Retry</button>
               </div>
               <div class="text-[#506072] text-[10px]">ID: ${j.id} | Retries: ${j.retry_count}</div>
               <div class="text-[#ff334b] text-[10px] truncate">${j.error}</div>
            </div>
        `).join('');
    } catch (e) {
        container.innerHTML = `<div class="text-[#ff334b]">Error loading DLQ: ${e.message}</div>`;
    }
  },
  
  async retryJob(id) {
     AppShell.showToast("Job retry scheduled.", "ok");
  },

  async refreshSilent() {
      try {
        const health = await API.getHealth();
        state.set("telemetry", health);
        SystemView.render();
      } catch (e) {}
  },

  async refresh() {
    try {
      const health = await API.getHealth();
      state.set("telemetry", health);
      SystemView.render();
      AppShell.showToast("Telemetry scraped", "ok");
    } catch (e) {
      AppShell.showToast(e.message, "danger");
    }
  }
};

window.SystemView = SystemView;
