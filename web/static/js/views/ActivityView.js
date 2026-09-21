// ==============================================================================
// OMNIAGENT: Monospace Real-Time Activity & Domain Event Stream View
// ==============================================================================
const ActivityView = {
  render() {
    const stage = document.getElementById("view-stage");
    if (!stage) return;

    const events = state.get("events") || [];

    stage.innerHTML = `
      <!-- View Header -->
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6 font-mono pb-4 border-b border-[#1d2630]">
        <div>
          <div class="flex items-center space-x-2">
            <span class="mono-label text-[#00f0ff]">AUDIT TRAIL & PUB/SUB</span>
            <span class="text-[#1d2630]">/</span>
            <span class="text-[10px] text-[#506072]">REAL-TIME DOMAIN EVENTS</span>
          </div>
          <h1 class="text-xl font-bold text-[#f4f7fa] tracking-tight">SYSTEM ACTIVITY STREAM</h1>
        </div>

        <button onclick="ActivityView.refresh()" class="px-3 py-1.5 rounded bg-[#11161d] hover:bg-[#161d27] border border-[#1d2630] text-xs font-mono text-[#8b98a8] hover:text-[#f4f7fa] transition flex items-center space-x-1.5">
          <i class="fa-solid fa-arrows-rotate text-[10px]"></i>
          <span>Refresh Events</span>
        </button>
      </div>

      <!-- Monospace Stream Terminal -->
      <div class="panel-aero bg-[#07090c] border-[#1d2630] rounded-lg overflow-hidden font-mono text-xs">
        <!-- Terminal Header -->
        <div class="bg-[#0d1117] px-4 py-2.5 border-b border-[#1d2630] flex items-center justify-between text-[11px] text-[#506072]">
          <div class="flex items-center space-x-2">
            <span class="w-2.5 h-2.5 rounded-full bg-[#1d2630]"></span>
            <span class="w-2.5 h-2.5 rounded-full bg-[#1d2630]"></span>
            <span class="w-2.5 h-2.5 rounded-full bg-[#1d2630]"></span>
            <span class="ml-2 text-[#8b98a8]">core.events.bus — Live Subscription</span>
          </div>
          <span>${events.length} EVENTS RECORDED</span>
        </div>

        <!-- Event Rows -->
        <div class="p-4 space-y-2 max-h-[640px] overflow-y-auto">
          ${events.length === 0 ? '<div class="text-[#506072] text-center py-8">No domain events recorded yet. Trigger tools or background jobs to populate.</div>' : ""}
          ${events.slice().reverse().map(e => {
            const time = e.timestamp ? e.timestamp.substring(11, 19) : "NOW";
            let tagColor = "text-[#00f0ff] bg-[#00f0ff]/10 border-[#00f0ff]/30";
            if (e.event_name.includes("approval")) tagColor = "text-[#ffb800] bg-[#ffb800]/10 border-[#ffb800]/30";
            if (e.event_name.includes("failed") || e.event_name.includes("error")) tagColor = "text-[#ff334b] bg-[#ff334b]/10 border-[#ff334b]/30";
            if (e.event_name.includes("completed") || e.event_name.includes("executed")) tagColor = "text-[#00e599] bg-[#00e599]/10 border-[#00e599]/30";

            return `
              <div class="p-2.5 rounded bg-[#0d1117] border border-[#1d2630] hover:border-[#2e3d4e] transition flex flex-col md:flex-row md:items-center justify-between gap-2">
                <div class="flex items-center space-x-3">
                  <span class="text-[#506072] text-[10px]">${time}</span>
                  <span class="px-2 py-0.5 rounded border text-[10px] font-semibold ${tagColor}">
                    ${e.event_name}
                  </span>
                  <span class="text-[#f4f7fa] text-xs">${JSON.stringify(e.payload || {})}</span>
                </div>
                <div class="text-[9px] text-[#506072] flex items-center space-x-2">
                  <span>ID: ${e.event_id ? e.event_id.substring(0, 8) : "local"}</span>
                  <span>SRC: ${e.user_id || "system"}</span>
                </div>
              </div>
            `;
          }).join("")}
        </div>
      </div>
    `;
  },

  async refresh() {
    try {
      const res = await API.getEvents(50);
      state.set("events", res.events || []);
      ActivityView.render();
      AppShell.showToast("Event bus refreshed", "ok");
    } catch (e) {
      AppShell.showToast(e.message, "danger");
    }
  }
};

window.ActivityView = ActivityView;
