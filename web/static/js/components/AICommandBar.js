// ==============================================================================
// OMNIAGENT: Global Persistent AI Command Bar & ReAct Executor
// ==============================================================================
class AICommandBar {
  static init() {
    const dock = document.getElementById("ai-command-dock");
    if (!dock) return;

    dock.innerHTML = `
      <div class="relative bg-[#0d1117]/95 backdrop-blur-md border border-[#2e3d4e] hover:border-[#00f0ff]/50 rounded-lg shadow-2xl p-1.5 transition-all duration-200">
        <!-- Input Row -->
        <form id="ai-cmd-form" class="flex items-center space-x-2">
          <div class="w-7 h-7 rounded bg-[#00f0ff]/10 flex items-center justify-center text-[#00f0ff] flex-shrink-0">
            <i id="ai-cmd-icon" class="fa-solid fa-wand-magic-sparkles text-xs"></i>
          </div>
          <input
            id="ai-cmd-input"
            type="text"
            placeholder="Ask OmniAgent anything... (e.g. \x27Add task: Solder CAN transceiver\x27, \x27Find INA219 datasheet\x27)"
            class="flex-1 bg-transparent text-xs font-mono text-[#f4f7fa] placeholder-[#506072] outline-none"
            autocomplete="off"
          />
          <button type="submit" id="ai-cmd-btn" class="px-3 py-1.5 rounded bg-[#161d27] hover:bg-[#1a222f] border border-[#1d2630] text-[11px] font-mono text-[#8b98a8] hover:text-[#00f0ff] transition flex items-center space-x-1">
            <span>Execute</span>
            <i class="fa-solid fa-arrow-turn-down text-[9px]"></i>
          </button>
        </form>

        <!-- Dynamic ReAct Reasoning Drawer -->
        <div id="ai-cmd-drawer" class="hidden mt-2 pt-2 border-t border-[#1d2630] text-xs font-mono max-h-56 overflow-y-auto space-y-1.5"></div>
      </div>
    `;

    document.getElementById("ai-cmd-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const input = document.getElementById("ai-cmd-input");
      const prompt = input?.value.trim();
      if (!prompt) return;

      AICommandBar.execute(prompt);
      if (input) input.value = "";
    });
  }

  static async execute(prompt) {
    const drawer = document.getElementById("ai-cmd-drawer");
    const icon = document.getElementById("ai-cmd-icon");
    if (!drawer || !icon) return;

    drawer.classList.remove("hidden");
    drawer.innerHTML = `
      <div class="flex items-center space-x-2 text-[#00f0ff]">
        <i class="fa-solid fa-circle-notch fa-spin text-xs"></i>
        <span>Reasoning: "${prompt}"...</span>
      </div>
    `;
    icon.className = "fa-solid fa-circle-notch fa-spin text-xs text-[#00f0ff]";

    try {
      const res = await API.executeReAct(prompt);
      icon.className = "fa-solid fa-wand-magic-sparkles text-xs";

      let actionsHtml = "";
      if (res.actions_taken && res.actions_taken.length > 0) {
        actionsHtml = `<div class="text-[10px] text-[#00e599]">Tools executed: ${res.actions_taken.join(", ")}</div>`;
      }

      let hitlHtml = "";
      if (res.hitl_required && res.approval_id) {
        hitlHtml = `
          <div class="mt-2 p-2 rounded bg-[#ffb800]/10 border border-[#ffb800]/30 flex items-center justify-between">
            <span class="text-[#ffb800] text-[11px]">Level 3 Action Intercepted (${res.approval_id})</span>
            <div class="flex space-x-1.5">
              <button onclick="AICommandBar.handleApproval('${res.approval_id}', true)" class="px-2 py-0.5 rounded bg-[#00e599]/20 text-[#00e599] text-[10px] hover:bg-[#00e599]/30">Approve</button>
              <button onclick="AICommandBar.handleApproval('${res.approval_id}', false)" class="px-2 py-0.5 rounded bg-[#ff334b]/20 text-[#ff334b] text-[10px] hover:bg-[#ff334b]/30">Reject</button>
            </div>
          </div>
        `;
      }

      drawer.innerHTML = `
        <div class="flex items-start justify-between">
          <div class="space-y-1">
            <div class="text-[10px] text-[#506072] uppercase">OmniAgent Response</div>
            <div class="text-[#f4f7fa] whitespace-pre-wrap leading-relaxed">${res.response}</div>
            ${actionsHtml}
            ${hitlHtml}
          </div>
          <button onclick="document.getElementById('ai-cmd-drawer').classList.add('hidden')" class="text-[#506072] hover:text-[#f4f7fa] text-xs px-1">✕</button>
        </div>
      `;

      if (window.app && window.app.refreshData) {
        window.app.refreshData();
      }
    } catch (err) {
      icon.className = "fa-solid fa-wand-magic-sparkles text-xs";
      drawer.innerHTML = `
        <div class="flex items-center justify-between text-[#ff334b]">
          <span>Execution error: ${err.message}</span>
          <button onclick="document.getElementById('ai-cmd-drawer').classList.add('hidden')" class="text-[#506072] hover:text-[#f4f7fa] text-xs">✕</button>
        </div>
      `;
    }
  }

  static async handleApproval(id, approve) {
    try {
      if (approve) {
        await API.approveRequest(id);
        AppShell.showToast(`Request ${id} Approved & Executed`, "ok");
      } else {
        await API.rejectRequest(id);
        AppShell.showToast(`Request ${id} Rejected`, "warn");
      }
      document.getElementById("ai-cmd-drawer")?.classList.add("hidden");
      if (window.app && window.app.refreshData) window.app.refreshData();
    } catch (e) {
      AppShell.showToast(`Approval error: ${e.message}`, "danger");
    }
  }
}

window.AICommandBar = AICommandBar;
