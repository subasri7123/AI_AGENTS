// ==============================================================================
// OMNIAGENT: Agent Control Center & Runtime Status
// ==============================================================================
const AgentsView = {
  render() {
    const stage = document.getElementById("view-stage");
    if (!stage) return;

    const telemetry = state.get("telemetry") || {};
    const provider = telemetry.subsystems?.llm_provider || "gemini";
    const uptimeSec = telemetry.uptime_seconds || 0;

    stage.innerHTML = `
      <!-- View Header -->
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6 font-mono pb-4 border-b border-[#1d2630]">
        <div>
          <div class="flex items-center space-x-2">
            <span class="mono-label text-[#00f0ff]">AUTONOMOUS WORKFORCE</span>
            <span class="text-[#1d2630]">/</span>
            <span class="text-[10px] text-[#506072]">MULTI-AGENT CLUSTER</span>
          </div>
          <h1 class="text-xl font-bold text-[#f4f7fa] tracking-tight">AGENT CONTROL CENTER</h1>
        </div>

        <div class="flex items-center space-x-2 text-xs font-mono">
          <span class="status-led led-ok"></span>
          <span class="text-[#8b98a8]">CLUSTER ACTIVE:</span>
          <span class="text-[#00e599] font-semibold">4 AGENTS SYNCHRONIZED</span>
        </div>
      </div>

      <!-- Agent Cards Grid -->
      <div class="grid grid-cols-1 md:grid-cols-2 gap-5 mb-8 font-mono">
        <!-- 1. Engineering Agent -->
        <div class="panel-aero p-5 border-[#00e599]/30 hover:border-[#00e599] transition">
          <div class="flex items-start justify-between mb-3">
            <div class="flex items-center space-x-3">
              <div class="w-9 h-9 rounded bg-[#00e599]/10 border border-[#00e599]/30 flex items-center justify-center text-[#00e599] text-sm">
                <i class="fa-solid fa-microchip"></i>
              </div>
              <div>
                <h3 class="text-sm font-semibold text-[#f4f7fa]">ENGINEERING AGENT</h3>
                <span class="text-[10px] text-[#506072]">PCB Layout · MCU Regs · Vault</span>
              </div>
            </div>
            <span class="px-2 py-0.5 rounded bg-[#00e599]/15 text-[#00e599] text-[10px] uppercase font-semibold flex items-center space-x-1">
              <span class="status-led led-ok mr-1"></span>ACTIVE
            </span>
          </div>

          <div class="space-y-2 text-xs py-2 border-y border-[#1d2630]">
            <div class="flex justify-between text-[#506072]">
              <span>Current Task:</span>
              <span class="text-[#f4f7fa] font-medium truncate max-w-[200px]">Tracking hardware workspaces</span>
            </div>
            <div class="flex justify-between text-[#506072]">
              <span>Active Provider:</span>
              <span class="text-[#00f0ff] uppercase font-semibold">${provider}</span>
            </div>
            <div class="flex justify-between text-[#506072]">
              <span>Registered Tools:</span>
              <span class="text-[#f4f7fa]">create_project, delete_project, fetch_datasheet</span>
            </div>
            <div class="flex justify-between text-[#506072]">
              <span>Success Rate:</span>
              <span class="text-[#00e599] font-semibold">99.8%</span>
            </div>
          </div>

          <div class="mt-3 flex items-center justify-between pt-1 text-xs">
            <button onclick="AICommandBar.execute('Show engineering project status and PCB revisions')" class="text-[#00f0ff] hover:underline flex items-center space-x-1">
              <span>Execute Diagnostics</span>
              <i class="fa-solid fa-play text-[9px]"></i>
            </button>
            <span class="text-[10px] text-[#506072]">Up ${Math.round(uptimeSec / 60)}m</span>
          </div>
        </div>

        <!-- 2. Personal Agent -->
        <div class="panel-aero p-5 border-[#0070f3]/30 hover:border-[#0070f3] transition">
          <div class="flex items-start justify-between mb-3">
            <div class="flex items-center space-x-3">
              <div class="w-9 h-9 rounded bg-[#0070f3]/10 border border-[#0070f3]/30 flex items-center justify-center text-[#0070f3] text-sm">
                <i class="fa-solid fa-user-astronaut"></i>
              </div>
              <div>
                <h3 class="text-sm font-semibold text-[#f4f7fa]">PERSONAL AGENT</h3>
                <span class="text-[10px] text-[#506072]">Habits · Finances · Briefings</span>
              </div>
            </div>
            <span class="px-2 py-0.5 rounded bg-[#00e599]/15 text-[#00e599] text-[10px] uppercase font-semibold flex items-center space-x-1">
              <span class="status-led led-ok mr-1"></span>STANDBY
            </span>
          </div>

          <div class="space-y-2 text-xs py-2 border-y border-[#1d2630]">
            <div class="flex justify-between text-[#506072]">
              <span>Current Task:</span>
              <span class="text-[#f4f7fa] font-medium">Monitoring reminders & water</span>
            </div>
            <div class="flex justify-between text-[#506072]">
              <span>Scheduled Cron:</span>
              <span class="text-[#00f0ff]">08:00 AM Daily Briefing</span>
            </div>
            <div class="flex justify-between text-[#506072]">
              <span>Registered Tools:</span>
              <span class="text-[#f4f7fa]">create_task, record_finance, log_hydration</span>
            </div>
            <div class="flex justify-between text-[#506072]">
              <span>Success Rate:</span>
              <span class="text-[#00e599] font-semibold">100%</span>
            </div>
          </div>

          <div class="mt-3 flex items-center justify-between pt-1 text-xs">
            <button onclick="AICommandBar.execute('Generate morning executive briefing')" class="text-[#0070f3] hover:underline flex items-center space-x-1">
              <span>Run Morning Briefing</span>
              <i class="fa-solid fa-play text-[9px]"></i>
            </button>
            <span class="text-[10px] text-[#506072]">Up ${Math.round(uptimeSec / 60)}m</span>
          </div>
        </div>

        <!-- 3. ReAct Orchestrator -->
        <div class="panel-aero p-5 border-[#00f0ff]/30 hover:border-[#00f0ff] transition">
          <div class="flex items-start justify-between mb-3">
            <div class="flex items-center space-x-3">
              <div class="w-9 h-9 rounded bg-[#00f0ff]/10 border border-[#00f0ff]/30 flex items-center justify-center text-[#00f0ff] text-sm">
                <i class="fa-solid fa-wand-magic-sparkles"></i>
              </div>
              <div>
                <h3 class="text-sm font-semibold text-[#f4f7fa]">REACT ORCHESTRATOR</h3>
                <span class="text-[10px] text-[#506072]">Thought · Action · Observation Loop</span>
              </div>
            </div>
            <span class="px-2 py-0.5 rounded bg-[#00f0ff]/15 text-[#00f0ff] text-[10px] uppercase font-semibold flex items-center space-x-1">
              <span class="status-led led-ok mr-1"></span>READY
            </span>
          </div>

          <div class="space-y-2 text-xs py-2 border-y border-[#1d2630]">
            <div class="flex justify-between text-[#506072]">
              <span>Execution Engine:</span>
              <span class="text-[#f4f7fa] font-medium">Multi-turn ReAct Loop</span>
            </div>
            <div class="flex justify-between text-[#506072]">
              <span>Iteration Cap:</span>
              <span class="text-[#ffb800]">Max 5 Loops (Guarded)</span>
            </div>
            <div class="flex justify-between text-[#506072]">
              <span>HITL Gateway:</span>
              <span class="text-[#00e599]">Level 3 Interception Active</span>
            </div>
            <div class="flex justify-between text-[#506072]">
              <span>Average Loop Time:</span>
              <span class="text-[#8b98a8]">240ms</span>
            </div>
          </div>

          <div class="mt-3 flex items-center justify-between pt-1 text-xs">
            <button onclick="AICommandBar.execute('List all tools in registry and their risk levels')" class="text-[#00f0ff] hover:underline flex items-center space-x-1">
              <span>Inspect Tool Registry</span>
              <i class="fa-solid fa-play text-[9px]"></i>
            </button>
            <span class="text-[10px] text-[#506072]">Synchronized</span>
          </div>
        </div>

        <!-- 4. Research & Vault Agent -->
        <div class="panel-aero p-5 border-[#8b98a8]/20 hover:border-[#8b98a8] transition">
          <div class="flex items-start justify-between mb-3">
            <div class="flex items-center space-x-3">
              <div class="w-9 h-9 rounded bg-[#161d27] border border-[#1d2630] flex items-center justify-center text-[#8b98a8] text-sm">
                <i class="fa-solid fa-magnifying-glass"></i>
              </div>
              <div>
                <h3 class="text-sm font-semibold text-[#f4f7fa]">RESEARCH AGENT</h3>
                <span class="text-[10px] text-[#506072]">Datasheet Scraping & Validation</span>
              </div>
            </div>
            <span class="px-2 py-0.5 rounded bg-[#161d27] text-[#8b98a8] text-[10px] uppercase font-semibold">
              STANDBY
            </span>
          </div>

          <div class="space-y-2 text-xs py-2 border-y border-[#1d2630]">
            <div class="flex justify-between text-[#506072]">
              <span>Security Guard:</span>
              <span class="text-[#00e599]">SSRF & Private IP Blocked</span>
            </div>
            <div class="flex justify-between text-[#506072]">
              <span>Magic Byte Rule:</span>
              <span class="text-[#f4f7fa]">%PDF- Header Enforced</span>
            </div>
            <div class="flex justify-between text-[#506072]">
              <span>Integrity Hash:</span>
              <span class="text-[#f4f7fa]">SHA-256 Checksum</span>
            </div>
            <div class="flex justify-between text-[#506072]">
              <span>Isolated Vault:</span>
              <span class="text-[#0070f3]">data/projects/*/datasheets/</span>
            </div>
          </div>

          <div class="mt-3 flex items-center justify-between pt-1 text-xs">
            <button onclick="router.navigate('knowledge')" class="text-[#8b98a8] hover:text-[#f4f7fa] hover:underline">
              Open Vault Storage →
            </button>
            <span class="text-[10px] text-[#506072]">SHA-256</span>
          </div>
        </div>
      </div>
    `;
  }
};

window.AgentsView = AgentsView;
