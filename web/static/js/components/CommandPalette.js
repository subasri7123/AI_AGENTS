// ==============================================================================
// OMNIAGENT: Global Fuzzy Command Palette (Cmd+K / Ctrl+K)
// ==============================================================================
class CommandPalette {
  static init() {
    window.addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        CommandPalette.toggle();
      }
      if (e.key === "Escape" && !document.getElementById("command-palette-modal")?.classList.contains("hidden")) {
        CommandPalette.close();
      }
    });
  }

  static toggle() {
    const modal = document.getElementById("command-palette-modal");
    if (!modal) return;
    if (modal.classList.contains("hidden")) {
      CommandPalette.open();
    } else {
      CommandPalette.close();
    }
  }

  static open() {
    const modal = document.getElementById("command-palette-modal");
    if (!modal) return;
    modal.classList.remove("hidden");

    modal.innerHTML = `
      <div class="w-full max-w-xl bg-[#0d1117] border border-[#2e3d4e] rounded-lg shadow-2xl overflow-hidden font-mono text-xs">
        <!-- Input Header -->
        <div class="p-3 border-b border-[#1d2630] flex items-center space-x-2.5">
          <i class="fa-solid fa-terminal text-[#00f0ff] text-xs"></i>
          <input id="cmd-input" type="text" placeholder="Type a command or search (e.g. flight controller, task, datasheet)..." class="w-full bg-transparent text-[#f4f7fa] placeholder-[#506072] outline-none text-xs" autofocus />
          <span class="kbd">ESC</span>
        </div>

        <!-- Command List -->
        <div id="cmd-results" class="max-h-72 overflow-y-auto p-2 space-y-1">
          <button onclick="router.navigate('overview'); CommandPalette.close();" class="cmd-item w-full flex items-center justify-between p-2 rounded hover:bg-[#11161d] text-[#8b98a8] hover:text-[#f4f7fa] transition">
            <span class="flex items-center space-x-2"><i class="fa-solid fa-gauge w-4"></i><span>Open Cockpit Overview</span></span>
            <span class="text-[10px] text-[#506072]">View</span>
          </button>
          <button onclick="router.navigate('engineering'); CommandPalette.close();" class="cmd-item w-full flex items-center justify-between p-2 rounded hover:bg-[#11161d] text-[#8b98a8] hover:text-[#f4f7fa] transition">
            <span class="flex items-center space-x-2"><i class="fa-solid fa-microchip w-4"></i><span>Open Engineering Center & PCB Workspace</span></span>
            <span class="text-[10px] text-[#506072]">View</span>
          </button>
          <button onclick="router.navigate('knowledge'); CommandPalette.close();" class="cmd-item w-full flex items-center justify-between p-2 rounded hover:bg-[#11161d] text-[#8b98a8] hover:text-[#f4f7fa] transition">
            <span class="flex items-center space-x-2"><i class="fa-solid fa-book-bookmark w-4"></i><span>Search Component Datasheets & Vault</span></span>
            <span class="text-[10px] text-[#506072]">Vault</span>
          </button>
          <button onclick="router.navigate('tasks'); CommandPalette.close();" class="cmd-item w-full flex items-center justify-between p-2 rounded hover:bg-[#11161d] text-[#8b98a8] hover:text-[#f4f7fa] transition">
            <span class="flex items-center space-x-2"><i class="fa-solid fa-list-check w-4"></i><span>Manage Tasks & Deliverables</span></span>
            <span class="text-[10px] text-[#506072]">Tasks</span>
          </button>
          <button onclick="router.navigate('approvals'); CommandPalette.close();" class="cmd-item w-full flex items-center justify-between p-2 rounded hover:bg-[#11161d] text-[#8b98a8] hover:text-[#f4f7fa] transition">
            <span class="flex items-center space-x-2"><i class="fa-solid fa-shield-halved w-4"></i><span>Check Pending Approvals (HITL)</span></span>
            <span class="text-[10px] text-[#506072]">Security</span>
          </button>
          <button onclick="router.navigate('system'); CommandPalette.close();" class="cmd-item w-full flex items-center justify-between p-2 rounded hover:bg-[#11161d] text-[#8b98a8] hover:text-[#f4f7fa] transition">
            <span class="flex items-center space-x-2"><i class="fa-solid fa-chart-line w-4"></i><span>System Health & Prometheus Telemetry</span></span>
            <span class="text-[10px] text-[#506072]">Metrics</span>
          </button>
          <button onclick="router.navigate('files'); CommandPalette.close();" class="cmd-item w-full flex items-center justify-between p-2 rounded hover:bg-[#11161d] text-[#8b98a8] hover:text-[#f4f7fa] transition">
            <span class="flex items-center space-x-2"><i class="fa-solid fa-hard-drive w-4"></i><span>Open Cloud & Local Storage Vault</span></span>
            <span class="text-[10px] text-[#506072]">Files</span>
          </button>
          <button onclick="router.navigate('news'); CommandPalette.close();" class="cmd-item w-full flex items-center justify-between p-2 rounded hover:bg-[#11161d] text-[#8b98a8] hover:text-[#f4f7fa] transition">
            <span class="flex items-center space-x-2"><i class="fa-solid fa-satellite-dish w-4"></i><span>Open Global Tech & Security Radar</span></span>
            <span class="text-[10px] text-[#506072]">News</span>
          </button>
        </div>

        <!-- Footer -->
        <div class="p-2 border-t border-[#1d2630] bg-[#11161d] flex items-center justify-between text-[10px] text-[#506072]">
          <span>Use ↑ ↓ to navigate</span>
          <span>ENTER to select</span>
        </div>
      </div>
    `;

    setTimeout(() => {
      document.getElementById("cmd-input")?.focus();
    }, 50);

    // Filter logic
    const input = document.getElementById("cmd-input");
    input?.addEventListener("input", (e) => {
      const q = e.target.value.toLowerCase();
      document.querySelectorAll(".cmd-item").forEach(item => {
        item.style.display = item.textContent.toLowerCase().includes(q) ? "flex" : "none";
      });
    });
  }

  static close() {
    const modal = document.getElementById("command-palette-modal");
    if (modal) modal.classList.add("hidden");
  }
}

window.CommandPalette = CommandPalette;
