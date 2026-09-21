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
        <div id="ai-cmd-drawer" class="hidden mt-2 pt-2 border-t border-[#1d2630] text-xs font-mono max-h-[32rem] overflow-y-auto space-y-2"></div>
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

  static formatMarkdown(text) {
    if (!text) return "";
    let html = text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");

    // Code blocks
    html = html.replace(/```(?:[a-zA-Z0-9_-]+)?\n([\s\S]*?)```/g, '<pre class="bg-[#11161d] p-2.5 rounded border border-[#1d2630] my-2 text-[11px] overflow-x-auto text-[#00e599]"><code>$1</code></pre>');

    // Inline code
    html = html.replace(/`([^`]+)`/g, '<code class="bg-[#161d27] px-1.5 py-0.5 rounded text-[#00f0ff] text-[11px] border border-[#1d2630]">$1</code>');

    // Headers
    html = html.replace(/^### (.*$)/gim, '<h4 class="text-[#00f0ff] font-bold text-xs mt-3 mb-1 font-mono tracking-wide">$1</h4>');
    html = html.replace(/^## (.*$)/gim, '<h3 class="text-[#00f0ff] font-bold text-sm mt-3 mb-1 font-mono tracking-wide">$1</h3>');
    html = html.replace(/^# (.*$)/gim, '<h2 class="text-[#00f0ff] font-bold text-base mt-3 mb-1 font-mono tracking-wide">$1</h2>');

    // Bold
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong class="text-[#f4f7fa] font-semibold">$1</strong>');

    // Italic
    html = html.replace(/\*([^*\n]+)\*/g, '<em class="text-[#8b98a8] italic">$1</em>');

    // Horizontal rule
    html = html.replace(/^---$/gim, '<div class="border-t border-[#1d2630] my-2"></div>');

    // Bullet points
    html = html.replace(/^[\*\-] (.*$)/gim, '<div class="flex items-start space-x-2 my-1 pl-1"><span class="text-[#00f0ff] flex-shrink-0">•</span><span class="text-[#f4f7fa]">$1</span></div>');

    // Paragraph breaks
    html = html.replace(/\n\n/g, '<div class="h-2"></div>');
    html = html.replace(/\n/g, '<br/>');

    return html;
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

      const agentBadge = res.agent_id ? `<span class="px-1.5 py-0.2 rounded bg-[#00f0ff]/10 text-[#00f0ff] text-[9px] border border-[#00f0ff]/30 uppercase font-mono">${res.agent_id}</span>` : "";

      drawer.innerHTML = `
        <div class="flex items-start justify-between">
          <div class="space-y-1.5 flex-1 pr-3">
            <div class="text-[10px] text-[#506072] uppercase flex items-center space-x-2">
              <span>OmniAgent Response</span>
              ${agentBadge}
            </div>
            <div class="text-[#f4f7fa] leading-relaxed text-xs font-mono">${AICommandBar.formatMarkdown(res.response)}</div>
            ${actionsHtml}
            ${hitlHtml}
          </div>
          <button onclick="document.getElementById('ai-cmd-drawer').classList.add('hidden')" class="text-[#506072] hover:text-[#f4f7fa] text-xs px-1 flex-shrink-0">✕</button>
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
