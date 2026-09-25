// ==============================================================================
// OMNIAGENT: Enterprise AppShell Component (Sidebar, Topbar & Toasts)
// ==============================================================================
class AppShell {
  static render() {
    const root = document.getElementById("app-root");
    if (!root) return;

    root.innerHTML = `
      <div class="app-container">
        <!-- Sidebar Navigation -->
        <div id="sidebar-backdrop" onclick="AppShell.toggleMobileSidebar(false)" class="hidden fixed inset-0 bg-black/60 backdrop-blur-xs z-30 md:hidden"></div>
        <aside id="app-sidebar" class="fixed md:static inset-y-0 left-0 -translate-x-full md:translate-x-0 w-64 bg-[#0d1117] border-r border-[#1d2630] flex flex-col justify-between flex-shrink-0 transition-transform duration-200 z-40 min-h-screen">
          <div>
            <!-- Brand Header -->
            <div class="h-14 px-4 border-b border-[#1d2630] flex items-center justify-between">
              <div class="flex items-center space-x-2.5">
                <div class="w-7 h-7 rounded bg-[#00f0ff]/10 border border-[#00f0ff]/30 flex items-center justify-center text-[#00f0ff] text-xs font-mono font-semibold">
                  Ω
                </div>
                <div class="flex flex-col">
                  <span class="font-bold text-xs tracking-wider text-[#f4f7fa] font-mono">OMNIAGENT</span>
                  <span class="text-[9px] text-[#506072] font-mono tracking-tight">AI OPERATING SYSTEM</span>
                </div>
              </div>
              <span class="text-[9px] px-1.5 py-0.5 rounded bg-[#161d27] border border-[#1d2630] text-[#8b98a8] font-mono">v2.4</span>
            </div>

            <!-- Navigation Links -->
            <nav class="p-3 space-y-5 text-xs font-mono">
              <!-- OVERVIEW -->
              <div>
                <div class="px-2 mb-1.5 mono-label">Overview</div>
                <button onclick="router.navigate('overview')" data-nav="overview" class="nav-btn w-full flex items-center space-x-2.5 px-2.5 py-2 rounded text-[#8b98a8] hover:text-[#f4f7fa] hover:bg-[#11161d] transition">
                  <i class="fa-solid fa-gauge text-xs w-4"></i>
                  <span>Cockpit</span>
                </button>
              </div>

              <!-- WORKSPACE -->
              <div>
                <div class="px-2 mb-1.5 mono-label">Workspace</div>
                <div class="space-y-0.5">
                  <button onclick="router.navigate('projects')" data-nav="projects" class="nav-btn w-full flex items-center space-x-2.5 px-2.5 py-2 rounded text-[#8b98a8] hover:text-[#f4f7fa] hover:bg-[#11161d] transition">
                    <i class="fa-solid fa-folder-tree text-xs w-4"></i>
                    <span>Projects</span>
                  </button>
                  <button onclick="router.navigate('engineering')" data-nav="engineering" class="nav-btn w-full flex items-center space-x-2.5 px-2.5 py-2 rounded text-[#8b98a8] hover:text-[#f4f7fa] hover:bg-[#11161d] transition">
                    <i class="fa-solid fa-microchip text-xs w-4"></i>
                    <span>Engineering</span>
                  </button>
                  <button onclick="router.navigate('knowledge')" data-nav="knowledge" class="nav-btn w-full flex items-center space-x-2.5 px-2.5 py-2 rounded text-[#8b98a8] hover:text-[#f4f7fa] hover:bg-[#11161d] transition">
                    <i class="fa-solid fa-book-bookmark text-xs w-4"></i>
                    <span>Knowledge Vault</span>
                  </button>
                  <button onclick="router.navigate('files')" data-nav="files" class="nav-btn w-full flex items-center space-x-2.5 px-2.5 py-2 rounded text-[#8b98a8] hover:text-[#f4f7fa] hover:bg-[#11161d] transition">
                    <i class="fa-solid fa-hard-drive text-xs w-4"></i>
                    <span>Cloud Storage</span>
                  </button>
                  <button onclick="router.navigate('news')" data-nav="news" class="nav-btn w-full flex items-center space-x-2.5 px-2.5 py-2 rounded text-[#8b98a8] hover:text-[#f4f7fa] hover:bg-[#11161d] transition">
                    <i class="fa-solid fa-satellite-dish text-xs w-4"></i>
                    <span>Global Radar</span>
                  </button>
                </div>
              </div>

              <!-- OPERATIONS -->
              <div>
                <div class="px-2 mb-1.5 mono-label">Operations</div>
                <div class="space-y-0.5">
                  <button onclick="router.navigate('tasks')" data-nav="tasks" class="nav-btn w-full flex items-center space-x-2.5 px-2.5 py-2 rounded text-[#8b98a8] hover:text-[#f4f7fa] hover:bg-[#11161d] transition">
                    <i class="fa-solid fa-list-check text-xs w-4"></i>
                    <span>Tasks & Habits</span>
                  </button>
                  <button onclick="router.navigate('activity')" data-nav="activity" class="nav-btn w-full flex items-center space-x-2.5 px-2.5 py-2 rounded text-[#8b98a8] hover:text-[#f4f7fa] hover:bg-[#11161d] transition">
                    <i class="fa-solid fa-terminal text-xs w-4"></i>
                    <span>Activity Log</span>
                  </button>
                  <button onclick="router.navigate('approvals')" data-nav="approvals" class="nav-btn w-full flex items-center justify-between px-2.5 py-2 rounded text-[#8b98a8] hover:text-[#f4f7fa] hover:bg-[#11161d] transition">
                    <div class="flex items-center space-x-2.5">
                      <i class="fa-solid fa-shield-halved text-xs w-4"></i>
                      <span>Approvals</span>
                    </div>
                    <span id="nav-approvals-badge" class="hidden px-1.5 py-0.2 rounded-full bg-[#ffb800]/20 text-[#ffb800] text-[10px] font-mono">0</span>
                  </button>
                </div>
              </div>

              <!-- PERSONAL -->
              <div>
                <div class="px-2 mb-1.5 mono-label">Personal</div>
                <button onclick="router.navigate('personal')" data-nav="personal" class="nav-btn w-full flex items-center space-x-2.5 px-2.5 py-2 rounded text-[#8b98a8] hover:text-[#f4f7fa] hover:bg-[#11161d] transition">
                  <i class="fa-solid fa-user-astronaut text-xs w-4"></i>
                  <span>Personal Ops</span>
                </button>
              </div>

              <!-- SYSTEM -->
              <div>
                <div class="px-2 mb-1.5 mono-label">System</div>
                <div class="space-y-0.5">
                  <button onclick="router.navigate('agents')" data-nav="agents" class="nav-btn w-full flex items-center space-x-2.5 px-2.5 py-2 rounded text-[#8b98a8] hover:text-[#f4f7fa] hover:bg-[#11161d] transition">
                    <i class="fa-solid fa-network-wired text-xs w-4"></i>
                    <span>Agents Center</span>
                  </button>
                  <button onclick="router.navigate('system')" data-nav="system" class="nav-btn w-full flex items-center space-x-2.5 px-2.5 py-2 rounded text-[#8b98a8] hover:text-[#f4f7fa] hover:bg-[#11161d] transition">
                    <i class="fa-solid fa-chart-line text-xs w-4"></i>
                    <span>Observability</span>
                  </button>
                  <button onclick="state.update({ settingsModalOpen: true }); if (window.SettingsModal) SettingsModal.open();" class="w-full flex items-center space-x-2.5 px-2.5 py-2 rounded text-[#8b98a8] hover:text-[#f4f7fa] hover:bg-[#11161d] transition">
                    <i class="fa-solid fa-sliders text-xs w-4"></i>
                    <span>Configuration</span>
                  </button>
                </div>
              </div>
            </nav>
          </div>

          <!-- Bottom Status & User Profile -->
          <div class="p-3 border-t border-[#1d2630] space-y-2">
            <div class="flex items-center justify-between text-[10px] font-mono text-[#8b98a8]">
              <div class="flex items-center space-x-1.5">
                <span class="status-led led-pulse-ok"></span>
                <span>SYSTEM ONLINE</span>
              </div>
              <span id="sidebar-uptime">UP 0m</span>
            </div>
            <div class="flex items-center space-x-2 p-1.5 rounded bg-[#11161d] border border-[#1d2630]">
              <div class="w-6 h-6 rounded bg-[#0070f3]/20 border border-[#0070f3]/40 flex items-center justify-center text-[#0070f3] text-xs font-semibold">
                G
              </div>
              <div class="flex flex-col min-w-0">
                <span class="text-xs text-[#f4f7fa] font-medium truncate">Gowtham</span>
                <span class="text-[9px] text-[#506072] font-mono truncate">Principal Engineer</span>
              </div>
            </div>
          </div>
        </aside>

        <!-- Main Content Area -->
        <div class="flex-1 flex flex-col min-w-0 overflow-y-auto">
          <!-- Top Telemetry Header -->
          <header class="h-14 border-b border-[#1d2630] bg-[#07090c]/90 backdrop-blur-md px-6 flex items-center justify-between sticky top-0 z-20">
            <!-- Left: Breadcrumb / View Title -->
            <div class="flex items-center space-x-3">
              <button onclick="AppShell.toggleMobileSidebar()" class="md:hidden text-[#8b98a8] hover:text-[#00f0ff] p-1.5 rounded transition focus:outline-none" aria-label="Toggle navigation menu"><i class="fa-solid fa-bars text-sm"></i></button>
              <span id="view-breadcrumb-parent" class="text-xs font-mono text-[#506072]">OMNIAGENT</span>
              <span class="text-xs text-[#1d2630]">/</span>
              <span id="view-breadcrumb-current" class="text-xs font-mono font-medium text-[#f4f7fa]">COCKPIT</span>
            </div>

            <!-- Center Telemetry Bar -->
            <div class="hidden lg:flex items-center space-x-4 text-[11px] font-mono">
              <div class="flex items-center space-x-1.5 text-[#8b98a8]">
                <span class="status-led led-ok"></span>
                <span>ENGINE:</span>
                <span id="top-engine-badge" class="text-[#00f0ff]">Gemini</span>
              </div>
              <span class="text-[#1d2630]">|</span>
              <div class="flex items-center space-x-1.5 text-[#8b98a8]">
                <span>AGENTS:</span>
                <span class="text-[#f4f7fa]">02 ACTIVE</span>
              </div>
              <span class="text-[#1d2630]">|</span>
              <div class="flex items-center space-x-1.5 text-[#8b98a8]">
                <span>QUEUE:</span>
                <span id="top-queue-badge" class="text-[#f4f7fa]">0 PENDING</span>
              </div>
            </div>

            <!-- Right: Search Command & Links -->
            <div class="flex items-center space-x-3">
              <!-- Command Palette Trigger -->
              <button onclick="if (window.CommandPalette) CommandPalette.toggle();" class="flex items-center space-x-2 px-2.5 py-1.5 rounded bg-[#11161d] border border-[#1d2630] hover:border-[#2e3d4e] text-xs font-mono text-[#8b98a8] transition">
                <i class="fa-solid fa-magnifying-glass text-[10px]"></i>
                <span class="hidden sm:inline">Search...</span>
                <span class="kbd">⌘K</span>
              </button>

              <!-- Telegram Link -->
              <a href="https://t.me/GowthamPersonalBot" target="_blank" class="flex items-center space-x-1.5 px-2.5 py-1.5 rounded bg-[#0070f3]/10 hover:bg-[#0070f3]/20 border border-[#0070f3]/30 text-[#0070f3] text-xs font-mono transition">
                <i class="fa-brands fa-telegram"></i>
                <span class="hidden sm:inline">Bot</span>
              </a>
            </div>
          </header>

          <!-- Dynamic View Stage -->
          <main id="view-stage" class="p-6 flex-1 max-w-7xl w-full mx-auto pb-24">
            <!-- Rendered view content injects here -->
          </main>
        </div>
      </div>

      <!-- Bottom Persistent AI Command Bar -->
      <div id="ai-command-dock" class="fixed bottom-4 left-1/2 -translate-x-1/2 w-full max-w-2xl px-4 z-40">
        <!-- Rendered by AICommandBar.js -->
      </div>

      <!-- Command Palette Modal -->
      <div id="command-palette-modal" class="hidden fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-start justify-center pt-24 px-4">
        <!-- Rendered by CommandPalette.js -->
      </div>

      <!-- Toast Notifications Container -->
      <div id="toast-container" class="fixed top-4 right-4 z-50 space-y-2 pointer-events-none"></div>
    `;
  }


  static toggleMobileSidebar(force) {
    const sidebar = document.getElementById("app-sidebar");
    const backdrop = document.getElementById("sidebar-backdrop");
    if (!sidebar) return;
    const isClosed = sidebar.classList.contains("-translate-x-full");
    const shouldOpen = force !== undefined ? force : isClosed;
    if (shouldOpen) {
      sidebar.classList.remove("-translate-x-full");
      if (backdrop) backdrop.classList.remove("hidden");
    } else {
      sidebar.classList.add("-translate-x-full");
      if (backdrop) backdrop.classList.add("hidden");
    }
  }

  static showToast(message, type = "info") {
    const container = document.getElementById("toast-container");
    if (!container) return;

    const toast = document.createElement("div");
    const colors = {
      ok: "border-[#00e599]/40 bg-[#0d1117] text-[#00e599]",
      warn: "border-[#ffb800]/40 bg-[#0d1117] text-[#ffb800]",
      danger: "border-[#ff334b]/40 bg-[#0d1117] text-[#ff334b]",
      info: "border-[#00f0ff]/40 bg-[#0d1117] text-[#f4f7fa]"
    };
    const styleClass = colors[type] || colors.info;

    toast.className = `pointer-events-auto px-4 py-2.5 rounded border ${styleClass} text-xs font-mono shadow-2xl flex items-center space-x-2.5 transition-all duration-200 transform translate-y-2 opacity-0`;
    toast.innerHTML = `
      <span class="status-led ${type === 'ok' ? 'led-ok' : type === 'danger' ? 'led-danger' : 'led-warn'}"></span>
      <span>${message}</span>
    `;

    container.appendChild(toast);
    requestAnimationFrame(() => {
      toast.classList.remove("translate-y-2", "opacity-0");
    });

    setTimeout(() => {
      toast.classList.add("opacity-0", "-translate-y-2");
      setTimeout(() => toast.remove(), 200);
    }, 4000);
  }
}

window.AppShell = AppShell;
