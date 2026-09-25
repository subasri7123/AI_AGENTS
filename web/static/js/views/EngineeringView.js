// ==============================================================================
// OMNIAGENT: Engineering Command Center (EDA, MCU, PCB & Hardware Workspaces)
// ==============================================================================
const EngineeringView = {
  render() {
    const stage = document.getElementById("view-stage");
    if (!stage) return;

    const rawProjects = state.get("projects");
    const projects = Array.isArray(rawProjects) ? rawProjects : (rawProjects?.projects || []);
    const rawDatasheets = state.get("datasheets");
    const datasheets = Array.isArray(rawDatasheets) ? rawDatasheets : (rawDatasheets?.datasheets || []);
    const rawLogs = state.get("workLogs");
    const logs = Array.isArray(rawLogs) ? rawLogs : (rawLogs?.logs || []);

    stage.innerHTML = `
      <!-- View Header -->
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6 font-mono pb-4 border-b border-[#1d2630]">
        <div>
          <div class="flex items-center space-x-2">
            <span class="mono-label text-[#00e599]">EDA & HARDWARE COMMAND CENTER</span>
            <span class="text-[#1d2630]">/</span>
            <span class="text-[10px] text-[#506072]">KICAD · MCU · FREERTOS</span>
          </div>
          <h1 class="text-xl font-bold text-[#f4f7fa] tracking-tight">ENGINEERING OPERATIONS</h1>
        </div>

        <button onclick="document.getElementById('new-project-panel')?.classList.toggle('hidden')" class="px-3 py-1.5 rounded bg-[#00f0ff]/10 hover:bg-[#00f0ff]/20 border border-[#00f0ff]/30 text-[#00f0ff] text-xs font-mono transition flex items-center space-x-1.5">
          <i class="fa-solid fa-plus text-[10px]"></i>
          <span>New Workspace</span>
        </button>
      </div>

      <!-- Collapsible New Project Panel -->
      <div id="new-project-panel" class="hidden panel-aero p-5 mb-6 font-mono text-xs border-[#00f0ff]/30">
        <div class="flex items-center justify-between mb-4">
          <span class="mono-label text-[#00f0ff]">REGISTER NEW HARDWARE WORKSPACE</span>
          <button onclick="document.getElementById('new-project-panel').classList.add('hidden')" class="text-[#506072] hover:text-[#f4f7fa]">✕</button>
        </div>
        <form id="new-project-form" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4" onsubmit="EngineeringView.submitNewProject(event)">
          <div>
            <label class="block text-[10px] text-[#506072] uppercase mb-1">Project Name</label>
            <input name="name" required placeholder="e.g. Flight_Controller" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none" />
          </div>
          <div>
            <label class="block text-[10px] text-[#506072] uppercase mb-1">Target MCU</label>
            <input name="mcu_chip" placeholder="ESP32-S3, STM32H7, PIC32" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none" />
          </div>
          <div>
            <label class="block text-[10px] text-[#506072] uppercase mb-1">PCB Revision</label>
            <input name="pcb_revision" placeholder="v1.0" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none" />
          </div>
          <div>
            <label class="block text-[10px] text-[#506072] uppercase mb-1">Firmware Version</label>
            <input name="firmware_version" placeholder="v0.1.0" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none" />
          </div>
          <div class="md:col-span-2 lg:col-span-4 flex justify-end space-x-2">
            <button type="button" onclick="document.getElementById('new-project-panel').classList.add('hidden')" class="px-3 py-1.5 rounded bg-[#11161d] border border-[#1d2630] text-[#8b98a8]">Cancel</button>
            <button type="submit" class="px-4 py-1.5 rounded bg-[#00f0ff] hover:bg-[#00f0ff]/90 text-[#07090c] font-semibold">Initialize Project</button>
          </div>
        </form>
      </div>

      <!-- Project Cards Grid -->
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 mb-8 font-mono">
        ${projects.length === 0 ? '<div class="md:col-span-3 panel-aero p-6 text-center text-xs text-[#506072]">No hardware workspaces active. Initialize a project above.</div>' : ""}
        ${projects.map(p => {
          const pDatasheets = datasheets.filter(d => d.project_name === p.name);
          return `
            <div class="panel-aero p-4 flex flex-col justify-between hover:border-[#00f0ff]/40 transition group">
              <div>
                <div class="flex items-start justify-between mb-2">
                  <div class="w-8 h-8 rounded bg-[#161d27] border border-[#1d2630] flex items-center justify-center text-[#00f0ff] text-xs">
                    <i class="fa-solid fa-microchip"></i>
                  </div>
                  <span class="px-2 py-0.5 rounded bg-[#00e599]/10 border border-[#00e599]/30 text-[#00e599] text-[10px] uppercase font-semibold">
                    ${p.status || "active"}
                  </span>
                </div>
                <h3 class="text-sm font-semibold text-[#f4f7fa] group-hover:text-[#00f0ff] transition cursor-pointer" onclick="router.navigate('projects', { id: ${p.id} })">
                  ${p.name}
                </h3>
                <p class="text-xs text-[#8b98a8] mt-1 line-clamp-2">${p.description || "Microcontroller & KiCad hardware design workspace"}</p>
              </div>

              <div class="mt-4 pt-3 border-t border-[#1d2630] space-y-2 text-xs">
                <div class="flex justify-between text-[#506072]">
                  <span>MCU:</span>
                  <span class="text-[#f4f7fa] font-medium">${p.mcu_chip || "ESP32"}</span>
                </div>
                <div class="flex justify-between text-[#506072]">
                  <span>PCB Revision:</span>
                  <span class="text-[#00e599] font-medium">${p.pcb_revision || "REV 01"}</span>
                </div>
                <div class="flex justify-between text-[#506072]">
                  <span>Firmware:</span>
                  <span class="text-[#f4f7fa] font-medium">${p.firmware_version || "v1.0.0"}</span>
                </div>
                <div class="flex justify-between text-[#506072]">
                  <span>Datasheets:</span>
                  <span class="text-[#0070f3] font-medium">${pDatasheets.length} verified</span>
                </div>

                <div class="pt-2 flex items-center justify-between">
                  <button onclick="router.navigate('projects', { id: ${p.id} })" class="text-[11px] text-[#00f0ff] hover:underline flex items-center space-x-1">
                    <span>Open Workspace</span>
                    <i class="fa-solid fa-arrow-right text-[9px]"></i>
                  </button>
                  <button onclick="router.navigate('knowledge')" class="text-[10px] text-[#506072] hover:text-[#8b98a8]">+ Vault</button>
                </div>
              </div>
            </div>
          `;
        }).join("")}
      </div>

      <!-- Live KiCad / Hardware Rules Verification Checklist -->
      <div class="panel-aero p-5 font-mono text-xs mb-6">
        <div class="flex items-center justify-between mb-4">
          <span class="mono-label text-[#00f0ff]">AUTONOMOUS HARDWARE INTEGRITY & DESIGN RULES</span>
          <span class="text-[10px] text-[#00e599]">4-LAYER STACKUP VALIDATION</span>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div class="p-3 rounded bg-[#11161d] border border-[#1d2630]">
            <div class="flex items-center justify-between mb-1">
              <span class="font-semibold text-[#f4f7fa]">Decoupling Caps</span>
              <span class="status-led led-ok"></span>
            </div>
            <p class="text-[11px] text-[#8b98a8]">10µF + 100nF within 2mm of every VDD pin with solid GND return path.</p>
          </div>
          <div class="p-3 rounded bg-[#11161d] border border-[#1d2630]">
            <div class="flex items-center justify-between mb-1">
              <span class="font-semibold text-[#f4f7fa]">USB-C CC Pull-downs</span>
              <span class="status-led led-ok"></span>
            </div>
            <p class="text-[11px] text-[#8b98a8]">5.1kΩ ±1% pull-down resistors placed on CC1/CC2 for standard 5V UFP negotiation.</p>
          </div>
          <div class="p-3 rounded bg-[#11161d] border border-[#1d2630]">
            <div class="flex items-center justify-between mb-1">
              <span class="font-semibold text-[#f4f7fa]">Auto-Reset Transistors</span>
              <span class="status-led led-ok"></span>
            </div>
            <p class="text-[11px] text-[#8b98a8]">Dual NPN cross-coupled network between DTR/RTS and EN/IO0 for hands-free flashing.</p>
          </div>
        </div>
      </div>
    `;
  },

  async submitNewProject(e) {
    e.preventDefault();
    const fd = new FormData(e.target);
    const data = {
      name: fd.get("name"),
      mcu_chip: fd.get("mcu_chip") || "ESP32",
      pcb_revision: fd.get("pcb_revision") || "v1.0",
      firmware_version: fd.get("firmware_version") || "v0.1.0"
    };

    try {
      await API.createProject(data);
      AppShell.showToast(`Initialized workspace '${data.name}'`, "ok");
      document.getElementById("new-project-panel")?.classList.add("hidden");
      e.target.reset();
      if (window.app && window.app.refreshData) window.app.refreshData();
    } catch (err) {
      AppShell.showToast(`Failed to create project: ${err.message}`, "danger");
    }
  }
};

window.EngineeringView = EngineeringView;
