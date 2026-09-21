// ==============================================================================
// OMNIAGENT: Human-in-the-Loop (HITL) Authorization Center
// ==============================================================================
const ApprovalsView = {
  render() {
    const stage = document.getElementById("view-stage");
    if (!stage) return;

    const approvals = state.get("approvals") || [];

    stage.innerHTML = `
      <!-- View Header -->
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6 font-mono pb-4 border-b border-[#1d2630]">
        <div>
          <div class="flex items-center space-x-2">
            <span class="mono-label text-[#ffb800]">GOVERNANCE & SAFETY GATEWAY</span>
            <span class="text-[#1d2630]">/</span>
            <span class="text-[10px] text-[#506072]">LEVEL 3 HUMAN CONFIRMATION</span>
          </div>
          <h1 class="text-xl font-bold text-[#f4f7fa] tracking-tight">APPROVAL CENTER</h1>
        </div>

        <button onclick="ApprovalsView.refresh()" class="px-3 py-1.5 rounded bg-[#11161d] hover:bg-[#161d27] border border-[#1d2630] text-xs font-mono text-[#8b98a8] hover:text-[#f4f7fa] transition flex items-center space-x-1.5">
          <i class="fa-solid fa-arrows-rotate text-[10px]"></i>
          <span>Check Pending</span>
        </button>
      </div>

      <!-- Overview Policy Banner -->
      <div class="panel-aero p-4 mb-6 font-mono text-xs border-[#ffb800]/30 bg-[#ffb800]/5 flex items-start space-x-3">
        <i class="fa-solid fa-triangle-exclamation text-[#ffb800] text-sm mt-0.5"></i>
        <div class="space-y-1">
          <span class="text-[#ffb800] font-semibold uppercase">Zero Silent Destructive Actions Policy</span>
          <p class="text-[#8b98a8] text-[11px] leading-relaxed">
            All Level 3 tools (such as deleting project workspaces, dropping database tables, or permanent memory purging) are halted immediately by the HITL Gateway. Operations will not execute until explicitly confirmed by the system owner.
          </p>
        </div>
      </div>

      <!-- Pending Approval Cards -->
      <div class="space-y-4 font-mono">
        <span class="mono-label">PENDING AUTHORIZATION QUEUE (${approvals.length})</span>

        ${approvals.length === 0 ? `
          <div class="panel-aero p-8 text-center text-xs text-[#506072] space-y-2">
            <i class="fa-solid fa-circle-check text-2xl text-[#00e599] block mb-1"></i>
            <span class="text-[#f4f7fa] font-semibold text-sm">No pending approvals</span>
            <p>All autonomous background tasks are executing within safe parameters (Risk Levels 0–2).</p>
          </div>
        ` : ""}

        ${approvals.map(req => `
          <div class="panel-aero p-5 border-[#ffb800]/50 space-y-4">
            <div class="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-[#1d2630] gap-2">
              <div class="flex items-center space-x-2.5">
                <span class="status-led led-warn"></span>
                <span class="text-sm font-semibold text-[#f4f7fa]">ACTION REQUIRES APPROVAL</span>
                <span class="px-2 py-0.5 rounded bg-[#ff334b]/20 text-[#ff334b] text-[10px] uppercase font-semibold">
                  RISK LEVEL ${req.risk_level || 3}
                </span>
              </div>
              <span class="text-[10px] text-[#506072]">REQUEST ID: <strong class="text-[#f4f7fa]">${req.id}</strong></span>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
              <div class="p-2.5 rounded bg-[#11161d] border border-[#1d2630]">
                <div class="text-[9px] text-[#506072] uppercase">Target Tool</div>
                <div class="text-[#00f0ff] font-semibold mt-0.5">${req.tool_name}</div>
              </div>
              <div class="p-2.5 rounded bg-[#11161d] border border-[#1d2630]">
                <div class="text-[9px] text-[#506072] uppercase">Reason</div>
                <div class="text-[#f4f7fa] font-medium mt-0.5 truncate">${req.reason || "Autonomous ReAct Action"}</div>
              </div>
              <div class="p-2.5 rounded bg-[#11161d] border border-[#1d2630]">
                <div class="text-[9px] text-[#506072] uppercase">Impact</div>
                <div class="text-[#ffb800] font-medium mt-0.5">${req.expected_result || "Modifies system state"}</div>
              </div>
              <div class="p-2.5 rounded bg-[#11161d] border border-[#1d2630]">
                <div class="text-[9px] text-[#506072] uppercase">Created At</div>
                <div class="text-[#8b98a8] mt-0.5">${req.created_at ? req.created_at.substring(11, 19) : "Just now"}</div>
              </div>
            </div>

            <div class="p-2.5 rounded bg-[#07090c] border border-[#1d2630] text-xs">
              <span class="text-[10px] text-[#506072] uppercase block mb-1">Execution Parameters</span>
              <code class="text-[#f4f7fa] whitespace-pre-wrap">${JSON.stringify(req.params, null, 2)}</code>
            </div>

            <div class="flex items-center justify-end space-x-3 pt-2">
              <button onclick="ApprovalsView.decide('${req.id}', false)" class="px-4 py-2 rounded bg-[#ff334b]/15 hover:bg-[#ff334b]/25 border border-[#ff334b]/40 text-[#ff334b] text-xs font-semibold transition flex items-center space-x-1.5">
                <i class="fa-solid fa-ban text-[10px]"></i>
                <span>Reject & Cancel</span>
              </button>
              <button onclick="ApprovalsView.decide('${req.id}', true)" class="px-5 py-2 rounded bg-[#00e599] hover:bg-[#00e599]/90 text-[#07090c] text-xs font-bold transition flex items-center space-x-1.5">
                <i class="fa-solid fa-check text-[10px]"></i>
                <span>Authorize & Execute</span>
              </button>
            </div>
          </div>
        `).join("")}
      </div>
    `;
  },

  async decide(id, approve) {
    try {
      if (approve) {
        await API.approveRequest(id);
        AppShell.showToast(`Action ${id} authorized and executed`, "ok");
      } else {
        await API.rejectRequest(id);
        AppShell.showToast(`Action ${id} rejected and cancelled`, "warn");
      }
      ApprovalsView.refresh();
      if (window.app && window.app.refreshData) window.app.refreshData();
    } catch (e) {
      AppShell.showToast(e.message, "danger");
    }
  },

  async refresh() {
    try {
      const res = await API.getPendingApprovals();
      state.set("approvals", res.pending || []);
      ApprovalsView.render();
      const badge = document.getElementById("nav-approvals-badge");
      if (badge) {
        badge.textContent = (res.pending || []).length;
        badge.classList.toggle("hidden", (res.pending || []).length === 0);
      }
    } catch (e) {
      AppShell.showToast(e.message, "danger");
    }
  }
};

window.ApprovalsView = ApprovalsView;
