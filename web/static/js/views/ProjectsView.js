// ==============================================================================
// OMNIAGENT: Engineering Projects Workspace & Deep Detail View
// ==============================================================================
const ProjectsView = {
  render(params = {}) {
    const stage = document.getElementById("view-stage");
    if (!stage) return;

    const rawProjects = state.get("projects");
    const projects = Array.isArray(rawProjects) ? rawProjects : (rawProjects?.projects || []);
    const activeId = params.id ? parseInt(params.id) : (projects[0]?.id || null);
    const activeProject = projects.find(p => p.id === activeId) || projects[0];

    if (!activeProject) {
      stage.innerHTML = `
        <div class="panel-aero p-8 text-center font-mono text-xs text-[#8b98a8]">
          <i class="fa-solid fa-folder-open text-2xl text-[#506072] mb-3 block"></i>
          <p class="text-[#f4f7fa] font-semibold text-sm">No hardware projects registered</p>
          <p class="mt-1 text-[#506072]">Create a project workspace to track PCB revisions, MCU architectures, and firmware.</p>
          <button onclick="router.navigate('engineering')" class="mt-4 px-3.5 py-1.5 rounded bg-[#00f0ff]/10 border border-[#00f0ff]/30 text-[#00f0ff] hover:bg-[#00f0ff]/20 transition">
            Create Project in Engineering Center →
          </button>
        </div>
      `;
      return;
    }

    const rawDatasheets = state.get("datasheets");
    const allDatasheets = Array.isArray(rawDatasheets) ? rawDatasheets : (rawDatasheets?.datasheets || []);
    const projectDatasheets = allDatasheets.filter(d => d.project_name === activeProject.name);
    const rawLogs = state.get("workLogs");
    const allWorkLogs = Array.isArray(rawLogs) ? rawLogs : (rawLogs?.logs || []);
    const projectLogs = allWorkLogs.filter(l => !l.project_name || l.project_name === activeProject.name);

    stage.innerHTML = `
      <!-- Workspace Header -->
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6 font-mono pb-4 border-b border-[#1d2630]">
        <div>
          <div class="flex items-center space-x-2.5">
            <h1 class="text-xl font-bold text-[#f4f7fa] tracking-tight">${activeProject.name}</h1>
            <span class="px-2 py-0.5 rounded bg-[#00e599]/15 border border-[#00e599]/30 text-[#00e599] text-[10px] uppercase font-semibold">
              ${activeProject.status || "In Development"}
            </span>
          </div>
          <p class="text-xs text-[#8b98a8] mt-1">${activeProject.description || "Microcontroller firmware & custom PCB hardware layout"}</p>
        </div>

        <!-- Project Switcher & Actions -->
        <div class="flex items-center space-x-2">
          <select id="project-selector" onchange="router.navigate('projects', { id: this.value })" class="bg-[#11161d] border border-[#1d2630] rounded px-3 py-1.5 text-xs text-[#f4f7fa] font-mono outline-none">
            ${projects.map(p => `<option value="${p.id}" ${p.id === activeProject.id ? "selected" : ""}>${p.name}</option>`).join("")}
          </select>
          <button onclick="ProjectsView.deleteProjectPrompt(${activeProject.id}, '${activeProject.name}')" class="px-2.5 py-1.5 rounded bg-[#ff334b]/10 hover:bg-[#ff334b]/20 border border-[#ff334b]/30 text-[#ff334b] text-xs transition">
            <i class="fa-solid fa-trash-can"></i>
          </button>
        </div>
      </div>

      <!-- Quick Metrics Ribbon -->
      <div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6 font-mono">
        <div class="panel-aero p-3">
          <span class="mono-label">MICROCONTROLLER</span>
          <div class="text-base font-semibold text-[#00f0ff] mt-1">${activeProject.mcu_chip || "ESP32"}</div>
          <div class="text-[10px] text-[#506072]">Target architecture</div>
        </div>
        <div class="panel-aero p-3">
          <span class="mono-label">PCB HARDWARE</span>
          <div class="text-base font-semibold text-[#00e599] mt-1">${activeProject.pcb_revision || "REV 01"}</div>
          <div class="text-[10px] text-[#506072]">Layout verified</div>
        </div>
        <div class="panel-aero p-3">
          <span class="mono-label">FIRMWARE</span>
          <div class="text-base font-semibold text-[#f4f7fa] mt-1">${activeProject.firmware_version || "v1.0.0"}</div>
          <div class="text-[10px] text-[#506072]">FreeRTOS / C</div>
        </div>
        <div class="panel-aero p-3">
          <span class="mono-label">DATASHEETS</span>
          <div class="text-base font-semibold text-[#0070f3] mt-1">${projectDatasheets.length} DOCUMENTS</div>
          <div class="text-[10px] text-[#506072]">Integrity verified</div>
        </div>
      </div>

      <!-- Main Deep Layout: Left Specs & Milestones, Right Timeline -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 font-mono">
        <!-- Left: Architecture & Milestone Stream (2 Cols) -->
        <div class="lg:col-span-2 space-y-6">
          <!-- MCU Specs & Registers Table -->
          <div class="panel-aero p-4">
            <div class="flex items-center justify-between mb-3">
              <span class="mono-label">HARDWARE ARCHITECTURE & BUS PINOUTS</span>
              <span class="text-[10px] text-[#00f0ff]">Structured Memory Sync</span>
            </div>
            <div class="overflow-x-auto">
              <table class="w-full text-left text-xs text-[#8b98a8]">
                <thead>
                  <tr class="border-b border-[#1d2630] text-[10px] uppercase text-[#506072]">
                    <th class="pb-2">Bus / Interface</th>
                    <th class="pb-2">GPIO Pins</th>
                    <th class="pb-2">Target Peripheral</th>
                    <th class="pb-2">Voltage / Speed</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-[#1d2630]/60">
                  <tr>
                    <td class="py-2 text-[#f4f7fa] font-semibold">I2C Master</td>
                    <td class="py-2">GPIO 21 (SDA), GPIO 22 (SCL)</td>
                    <td class="py-2">INA219 Current Sensor</td>
                    <td class="py-2 text-[#00e599]">3.3V @ 400kHz</td>
                  </tr>
                  <tr>
                    <td class="py-2 text-[#f4f7fa] font-semibold">SPI Bus</td>
                    <td class="py-2">GPIO 18(CLK), 19(MISO), 23(MOSI)</td>
                    <td class="py-2">MAX31865 RTD Converter</td>
                    <td class="py-2 text-[#00e599]">3.3V @ 10MHz</td>
                  </tr>
                  <tr>
                    <td class="py-2 text-[#f4f7fa] font-semibold">UART Bridge</td>
                    <td class="py-2">GPIO 1 (TX), GPIO 3 (RX)</td>
                    <td class="py-2">CH340C Programming Port</td>
                    <td class="py-2 text-[#00e599]">115200 Baud</td>
                  </tr>
                  <tr>
                    <td class="py-2 text-[#f4f7fa] font-semibold">Power Rails</td>
                    <td class="py-2">VBUS (5.0V), VDD (3.3V)</td>
                    <td class="py-2">LDO / Buck Decoupling</td>
                    <td class="py-2 text-[#00e599]">±20mV Ripple</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Project Milestone Activity Feed -->
          <div class="panel-aero p-4">
            <div class="flex items-center justify-between mb-3">
              <span class="mono-label">ENGINEERING MILESTONES & COMMITS</span>
              <button onclick="ProjectsView.openLogModal('${activeProject.name}')" class="text-xs text-[#00f0ff] hover:underline">+ Log Milestone</button>
            </div>
            <div class="space-y-3 text-xs">
              ${projectLogs.length === 0 ? '<div class="text-[#506072]">No milestones logged yet.</div>' : ""}
              ${projectLogs.slice(0, 5).map(l => `
                <div class="p-2.5 rounded bg-[#11161d] border border-[#1d2630]">
                  <div class="flex items-center justify-between text-[10px] text-[#506072] mb-1">
                    <span class="text-[#00f0ff] uppercase font-semibold">${l.log_type || "milestone"}</span>
                    <span>${l.created_at || "Recent"}</span>
                  </div>
                  <div class="text-[#f4f7fa] font-medium">${l.title}</div>
                  ${l.details ? `<div class="text-[#8b98a8] mt-1 text-[11px]">${l.details}</div>` : ""}
                </div>
              `).join("")}
            </div>
          </div>
        </div>

        <!-- Right: Technical Engineering Revision Timeline (1 Col) -->
        <div class="space-y-6">
          <div class="panel-aero p-4">
            <span class="mono-label block mb-4">ENGINEERING LIFECYCLE TIMELINE</span>
            <div class="relative pl-6 space-y-6 before:absolute before:left-2 before:top-2 before:bottom-2 before:w-0.5 before:bg-[#1d2630]">
              <!-- Step 1 -->
              <div class="relative">
                <span class="absolute -left-6 top-1 w-2.5 h-2.5 rounded-full bg-[#00e599] ring-4 ring-[#0d1117]"></span>
                <div class="text-xs font-semibold text-[#f4f7fa]">PROJECT INITIALIZED</div>
                <div class="text-[10px] text-[#506072]">Architecture & MCU defined</div>
              </div>
              <!-- Step 2 -->
              <div class="relative">
                <span class="absolute -left-6 top-1 w-2.5 h-2.5 rounded-full bg-[#00e599] ring-4 ring-[#0d1117]"></span>
                <div class="text-xs font-semibold text-[#f4f7fa]">SCHEMATIC REV 01</div>
                <div class="text-[10px] text-[#506072]">Decoupling & power budget verified</div>
              </div>
              <!-- Step 3 -->
              <div class="relative">
                <span class="absolute -left-6 top-1 w-2.5 h-2.5 rounded-full bg-[#00e599] ring-4 ring-[#0d1117]"></span>
                <div class="text-xs font-semibold text-[#f4f7fa]">PCB LAYOUT REV 02</div>
                <div class="text-[10px] text-[#506072]">4-layer impedance matched traces</div>
              </div>
              <!-- Step 4 -->
              <div class="relative">
                <span class="absolute -left-6 top-1 w-2.5 h-2.5 rounded-full bg-[#00f0ff] ring-4 ring-[#0d1117]"></span>
                <div class="text-xs font-semibold text-[#00f0ff]">FIRMWARE ${activeProject.firmware_version || "v1.0"}</div>
                <div class="text-[10px] text-[#506072]">Active development branch</div>
              </div>
              <!-- Step 5 -->
              <div class="relative">
                <span class="absolute -left-6 top-1 w-2.5 h-2.5 rounded-full bg-[#506072] ring-4 ring-[#0d1117]"></span>
                <div class="text-xs font-semibold text-[#506072]">SYSTEM VALIDATION</div>
                <div class="text-[10px] text-[#506072]">Thermal & EMC compliance</div>
              </div>
            </div>
          </div>

          <!-- Component Datasheets in Project -->
          <div class="panel-aero p-4">
            <div class="flex items-center justify-between mb-3">
              <span class="mono-label">PROJECT DATASHEETS</span>
              <button onclick="router.navigate('knowledge')" class="text-xs text-[#00f0ff] hover:underline">+ Add</button>
            </div>
            <div class="space-y-2 text-xs">
              ${projectDatasheets.length === 0 ? '<div class="text-[#506072]">No datasheets attached to this workspace.</div>' : ""}
              ${projectDatasheets.map(d => `
                <a href="${d.file_path || '#'}" target="_blank" class="flex items-center justify-between p-2 rounded bg-[#11161d] hover:bg-[#161d27] border border-[#1d2630] text-[#8b98a8] hover:text-[#00f0ff] transition">
                  <div class="flex items-center space-x-2">
                    <i class="fa-solid fa-file-pdf text-[#ff334b]"></i>
                    <span class="font-semibold text-[#f4f7fa]">${d.part_number}</span>
                  </div>
                  <span class="text-[10px] text-[#506072]">${d.file_size_kb || 0} KB</span>
                </a>
              `).join("")}
            </div>
          </div>
        </div>
      </div>
    `;
  },

  async deleteProjectPrompt(id, name) {
    if (confirm(`Trigger Level 3 Destructive Action: Delete project ? This requires Human-in-the-Loop approval.`)) {
      try {
        await AICommandBar.execute(`Delete project ${id}`);
      } catch (e) {
        AppShell.showToast(e.message, "danger");
      }
    }
  },

  openLogModal(projectName) {
    const title = prompt(`Log new engineering milestone for ${projectName}:`);
    if (!title) return;
    API.createWorkLog({ project_name: projectName, log_type: "firmware", title })
      .then(() => {
        AppShell.showToast("Milestone logged successfully", "ok");
        if (window.app && window.app.refreshData) window.app.refreshData();
      })
      .catch(e => AppShell.showToast(e.message, "danger"));
  }
};

window.ProjectsView = ProjectsView;
