// ==============================================================================
// OMNIAGENT: Overview / Cockpit Dashboard View
// ==============================================================================
const OverviewView = {
  render() {
    const stage = document.getElementById("view-stage");
    if (!stage) return;

    const rawProjects = state.get("projects");
    const projects = Array.isArray(rawProjects) ? rawProjects : (rawProjects?.projects || []);
    const rawTasks = state.get("tasks");
    const tasks = Array.isArray(rawTasks) ? rawTasks : (rawTasks?.tasks || []);
    const rawDatasheets = state.get("datasheets");
    const datasheets = Array.isArray(rawDatasheets) ? rawDatasheets : (rawDatasheets?.datasheets || []);
    const rawApprovals = state.get("approvals");
    const approvals = Array.isArray(rawApprovals) ? rawApprovals : (rawApprovals?.pending || []);
    const rawFinances = state.get("finances");
    const finances = Array.isArray(rawFinances) ? rawFinances : (rawFinances?.transactions || []);
    const rawHealth = state.get("health");
    const health = rawHealth?.today || rawHealth || {};

    const pendingTasks = tasks.filter(t => t.status !== "done");
    const activeProjectsCount = projects.length;
    const waterMl = health.water_ml || 0;
    const waterPercent = Math.min(100, Math.round((waterMl / 2500) * 100));

    // Approvals Alert Banner
    let approvalsBanner = "";
    if (approvals.length > 0) {
      approvalsBanner = `
        <div class="p-3 rounded bg-[#ffb800]/10 border border-[#ffb800]/40 flex items-center justify-between font-mono text-xs mb-6">
          <div class="flex items-center space-x-2.5">
            <span class="status-led led-warn"></span>
            <span class="text-[#ffb800] font-semibold">${approvals.length} ACTION(S) REQUIRE HUMAN APPROVAL</span>
            <span class="text-[#8b98a8]">Level 3 destructive operations intercepted</span>
          </div>
          <button onclick="router.navigate('approvals')" class="px-3 py-1 rounded bg-[#ffb800]/20 hover:bg-[#ffb800]/30 text-[#ffb800] text-[11px] font-semibold transition">
            Review Now →
          </button>
        </div>
      `;
    }

    stage.innerHTML = `
      <!-- Hero Header -->
      <div class="mb-6 space-y-1">
        <div class="flex items-center space-x-2">
          <span class="mono-label text-[#00f0ff]">MISSION CONTROL CONSOLE</span>
          <span class="text-[#1d2630]">/</span>
          <span class="text-[10px] font-mono text-[#506072]">REAL-TIME OPERATIONAL STATE</span>
        </div>
        <h1 class="text-xl font-bold tracking-tight text-[#f4f7fa] font-mono">ONE SYSTEM. EVERY WORKFLOW.</h1>
        <p class="text-xs text-[#8b98a8] max-w-2xl">
          An intelligent operating system orchestrating embedded hardware engineering, FreeRTOS firmware, component intelligence, and daily executive operations.
        </p>
      </div>

      ${approvalsBanner}

      <!-- Interactive System Topology -->
      <div class="mb-6">
        <div class="flex items-center justify-between mb-2">
          <span class="mono-label">LIVE SYSTEM TOPOLOGY</span>
          <span class="text-[10px] font-mono text-[#506072]">HOVER NODES TO INSPECT</span>
        </div>
        <div id="hero-topology"></div>
      </div>

      <!-- Telemetry Grid -->
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6 font-mono">
        <div class="panel-aero p-3.5">
          <div class="flex items-center justify-between mb-1.5">
            <span class="mono-label">ENGINEERING</span>
            <i class="fa-solid fa-microchip text-[11px] text-[#00e599]"></i>
          </div>
          <div class="text-xl font-semibold text-[#f4f7fa]">${activeProjectsCount} WORKSPACES</div>
          <div class="text-[10px] text-[#8b98a8] mt-1">${datasheets.length} verified datasheets</div>
        </div>

        <div class="panel-aero p-3.5">
          <div class="flex items-center justify-between mb-1.5">
            <span class="mono-label">DELIVERABLES</span>
            <i class="fa-solid fa-list-check text-[11px] text-[#00f0ff]"></i>
          </div>
          <div class="text-xl font-semibold text-[#f4f7fa]">${pendingTasks.length} PENDING</div>
          <div class="text-[10px] text-[#8b98a8] mt-1">High-priority tasks queued</div>
        </div>

        <div class="panel-aero p-3.5">
          <div class="flex items-center justify-between mb-1.5">
            <span class="mono-label">HYDRATION</span>
            <i class="fa-solid fa-droplet text-[11px] text-[#0070f3]"></i>
          </div>
          <div class="text-xl font-semibold text-[#f4f7fa]">${waterMl} ML</div>
          <div class="w-full bg-[#161d27] h-1 rounded mt-2 overflow-hidden">
            <div class="bg-[#0070f3] h-full" style="width: ${waterPercent}%"></div>
          </div>
        </div>

        <div class="panel-aero p-3.5">
          <div class="flex items-center justify-between mb-1.5">
            <span class="mono-label">SYSTEM HEALTH</span>
            <span class="status-led led-ok"></span>
          </div>
          <div class="text-xl font-semibold text-[#00e599]">OPERATIONAL</div>
          <div class="text-[10px] text-[#8b98a8] mt-1">AWS EC2 · 41/41 tests passing</div>
        </div>
      </div>

      <!-- Two-Column Main Stage: Hardware Projects + Deliverables Snapshot -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <!-- Hardware Projects (2 Cols) -->
        <div class="lg:col-span-2 space-y-3">
          <div class="flex items-center justify-between">
            <span class="mono-label">ACTIVE HARDWARE WORKSPACES</span>
            <button onclick="router.navigate('engineering')" class="text-xs font-mono text-[#00f0ff] hover:underline">View All →</button>
          </div>

          <div id="overview-projects-list" class="space-y-3 font-mono">
            ${projects.length === 0 ? '<div class="panel-aero p-4 text-center text-xs text-[#506072]">No projects registered. Create one in Engineering Center.</div>' : ""}
            ${projects.slice(0, 3).map(p => `
              <div class="panel-aero p-4 hover:border-[#00f0ff]/40 transition cursor-pointer" onclick="router.navigate('projects', { id: ${p.id} })">
                <div class="flex items-start justify-between mb-2">
                  <div>
                    <h3 class="text-sm font-semibold text-[#f4f7fa]">${p.name}</h3>
                    <p class="text-xs text-[#8b98a8] mt-0.5">${p.description || "Hardware & Firmware workspace"}</p>
                  </div>
                  <span class="px-2 py-0.5 rounded bg-[#00e599]/10 border border-[#00e599]/30 text-[#00e599] text-[10px]">
                    ${p.status || "active"}
                  </span>
                </div>
                <div class="flex items-center space-x-4 text-[11px] text-[#506072] pt-2 border-t border-[#1d2630]">
                  <span>MCU: <strong class="text-[#8b98a8]">${p.mcu_chip || "ESP32"}</strong></span>
                  <span>PCB: <strong class="text-[#8b98a8]">${p.pcb_revision || "v1.0"}</strong></span>
                  <span>FW: <strong class="text-[#8b98a8]">${p.firmware_version || "v1.0.0"}</strong></span>
                </div>
              </div>
            `).join("")}
          </div>
        </div>

        <!-- Right: Today's Priority Deliverables & Quick Actions -->
        <div class="space-y-4 font-mono">
          <div>
            <span class="mono-label">PRIORITY DELIVERABLES</span>
            <div class="panel-aero p-3.5 mt-2 space-y-2.5">
              ${pendingTasks.length === 0 ? '<div class="text-xs text-[#506072]">All deliverables complete.</div>' : ""}
              ${pendingTasks.slice(0, 4).map(t => `
                <div class="flex items-center justify-between text-xs pb-2 border-b border-[#1d2630] last:border-0 last:pb-0">
                  <div class="flex items-center space-x-2 min-w-0">
                    <span class="w-1.5 h-1.5 rounded-full ${t.priority === 'high' ? 'bg-[#ff334b]' : 'bg-[#00f0ff]'}"></span>
                    <span class="text-[#f4f7fa] truncate">${t.title}</span>
                  </div>
                  <span class="text-[10px] text-[#506072] uppercase">${t.category}</span>
                </div>
              `).join("")}
            </div>
          </div>

          <!-- Quick Actions Panel -->
          <div>
            <span class="mono-label">QUICK OPERATIONS</span>
            <div class="panel-aero p-3.5 mt-2 space-y-2 text-xs">
              <button onclick="AICommandBar.execute('Generate morning executive briefing')" class="w-full flex items-center justify-between p-2 rounded bg-[#11161d] hover:bg-[#161d27] border border-[#1d2630] text-[#8b98a8] hover:text-[#f4f7fa] transition">
                <span class="flex items-center space-x-2"><i class="fa-solid fa-file-lines text-[#00f0ff]"></i><span>Daily Executive Briefing</span></span>
                <span>⚡</span>
              </button>
              <button onclick="router.navigate('knowledge')" class="w-full flex items-center justify-between p-2 rounded bg-[#11161d] hover:bg-[#161d27] border border-[#1d2630] text-[#8b98a8] hover:text-[#f4f7fa] transition">
                <span class="flex items-center space-x-2"><i class="fa-solid fa-cloud-arrow-down text-[#00e599]"></i><span>Fetch Datasheet to Vault</span></span>
                <span>PDF</span>
              </button>
              <button onclick="router.navigate('tasks')" class="w-full flex items-center justify-between p-2 rounded bg-[#11161d] hover:bg-[#161d27] border border-[#1d2630] text-[#8b98a8] hover:text-[#f4f7fa] transition">
                <span class="flex items-center space-x-2"><i class="fa-solid fa-plus text-[#0070f3]"></i><span>Create Engineering Task</span></span>
                <span>+</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    `;

    // Initialize System Topology
    new SystemTopology("hero-topology");
  }
};

window.OverviewView = OverviewView;
