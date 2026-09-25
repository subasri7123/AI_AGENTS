// ==============================================================================
// OMNIAGENT: Advanced Engineering & Deliverables Task Matrix View
// ==============================================================================
const TasksView = {
  render() {
    const stage = document.getElementById("view-stage");
    if (!stage) return;

    const tasks = state.get("tasks") || [];
    const filter = state.get("taskFilter") || "all";

    const filtered = tasks.filter(t => {
      if (filter === "pending") return t.status !== "done";
      if (filter === "completed") return t.status === "done";
      if (filter === "high") return t.priority === "high" && t.status !== "done";
      return true;
    });

    stage.innerHTML = `
      <!-- View Header -->
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6 font-mono pb-4 border-b border-[#1d2630]">
        <div>
          <div class="flex items-center space-x-2">
            <span class="mono-label text-[#00f0ff]">TASK ORCHESTRATION</span>
            <span class="text-[#1d2630]">/</span>
            <span class="text-[10px] text-[#506072]">PRIORITY QUEUE</span>
          </div>
          <h1 class="text-xl font-bold text-[#f4f7fa] tracking-tight">DELIVERABLES & TASKS</h1>
        </div>

        <button onclick="document.getElementById('new-task-panel')?.classList.toggle('hidden')" class="px-3.5 py-1.5 rounded bg-[#00f0ff] hover:bg-[#00f0ff]/90 text-[#07090c] text-xs font-mono font-bold transition flex items-center space-x-1.5">
          <i class="fa-solid fa-plus text-xs"></i>
          <span>Create Task</span>
        </button>
      </div>

      <!-- Collapsible Quick Task Input Panel -->
      <div id="new-task-panel" class="hidden panel-aero p-5 mb-6 font-mono text-xs border-[#00f0ff]/40">
        <div class="flex items-center justify-between mb-4">
          <span class="mono-label text-[#00f0ff]">NEW DELIVERABLE SPECIFICATION</span>
          <button onclick="document.getElementById('new-task-panel').classList.add('hidden')" class="text-[#506072] hover:text-[#f4f7fa]">✕</button>
        </div>
        <form onsubmit="TasksView.submitTask(event)" class="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div class="md:col-span-2">
            <label class="block text-[10px] text-[#506072] uppercase mb-1">Task Title</label>
            <input name="title" required placeholder="e.g. Solder CAN transceiver RevB" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none" />
          </div>
          <div>
            <label class="block text-[10px] text-[#506072] uppercase mb-1">Priority</label>
            <select name="priority" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none">
              <option value="high">High (Level 1)</option>
              <option value="medium" selected>Medium</option>
              <option value="low">Low</option>
            </select>
          </div>
          <div>
            <label class="block text-[10px] text-[#506072] uppercase mb-1">Category</label>
            <select name="category" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none">
              <option value="Hardware">Hardware / PCB</option>
              <option value="Firmware">Firmware / FreeRTOS</option>
              <option value="Personal">Personal Ops</option>
              <option value="Research">Research / Docs</option>
            </select>
          </div>
          <div class="md:col-span-4 flex justify-end space-x-2">
            <button type="button" onclick="document.getElementById('new-task-panel').classList.add('hidden')" class="px-3 py-1.5 rounded bg-[#11161d] border border-[#1d2630] text-[#8b98a8]">Cancel</button>
            <button type="submit" class="px-4 py-1.5 rounded bg-[#00f0ff] hover:bg-[#00f0ff]/90 text-[#07090c] font-bold">Queue Deliverable</button>
          </div>
        </form>
      </div>

      <!-- Filters Ribbon -->
      <div class="flex items-center space-x-2 mb-4 font-mono text-xs">
        <button onclick="state.set('taskFilter', 'all'); TasksView.render();" class="px-3 py-1 rounded border ${filter === 'all' ? 'border-[#00f0ff] bg-[#00f0ff]/10 text-[#00f0ff]' : 'border-[#1d2630] text-[#8b98a8] hover:text-[#f4f7fa]'} transition">
          All (${tasks.length})
        </button>
        <button onclick="state.set('taskFilter', 'pending'); TasksView.render();" class="px-3 py-1 rounded border ${filter === 'pending' ? 'border-[#00f0ff] bg-[#00f0ff]/10 text-[#00f0ff]' : 'border-[#1d2630] text-[#8b98a8] hover:text-[#f4f7fa]'} transition">
          Pending (${tasks.filter(t => t.status !== 'done').length})
        </button>
        <button onclick="state.set('taskFilter', 'high'); TasksView.render();" class="px-3 py-1 rounded border ${filter === 'high' ? 'border-[#ff334b] bg-[#ff334b]/10 text-[#ff334b]' : 'border-[#1d2630] text-[#8b98a8] hover:text-[#f4f7fa]'} transition">
          High Priority (${tasks.filter(t => t.priority === 'high' && t.status !== 'done').length})
        </button>
        <button onclick="state.set('taskFilter', 'completed'); TasksView.render();" class="px-3 py-1 rounded border ${filter === 'completed' ? 'border-[#00e599] bg-[#00e599]/10 text-[#00e599]' : 'border-[#1d2630] text-[#8b98a8] hover:text-[#f4f7fa]'} transition">
          Completed (${tasks.filter(t => t.status === 'done').length})
        </button>
      </div>

      <!-- Task Items Table -->
      <div class="panel-aero overflow-hidden font-mono text-xs">
        <div class="p-3 bg-[#0d1117] border-b border-[#1d2630] flex items-center justify-between text-[10px] text-[#506072] uppercase">
          <span>Deliverable Matrix</span>
          <span>Status / Actions</span>
        </div>

        <div class="divide-y divide-[#1d2630]/60 max-h-[580px] overflow-y-auto">
          ${filtered.length === 0 ? '<div class="p-8 text-center text-[#506072]">No tasks matching selected filter.</div>' : ""}
          ${filtered.map(t => {
            const isDone = t.status === "done";
            let priorityBadge = "text-[#8b98a8] bg-[#161d27]";
            if (t.priority === "high") priorityBadge = "text-[#ff334b] bg-[#ff334b]/10 border border-[#ff334b]/30";
            if (t.priority === "medium") priorityBadge = "text-[#00f0ff] bg-[#00f0ff]/10 border border-[#00f0ff]/30";

            return `
              <div class="p-3.5 flex items-center justify-between hover:bg-[#11161d]/50 transition group">
                <div class="flex items-center space-x-3 min-w-0">
                  <input
                    type="checkbox"
                    ${isDone ? "checked" : ""}
                    onchange="TasksView.toggleDone(${t.id}, this.checked)"
                    class="rounded border-[#1d2630] bg-[#11161d] text-[#00f0ff] focus:ring-0 cursor-pointer w-4 h-4"
                  />
                  <div class="min-w-0">
                    <span class="text-xs ${isDone ? 'line-through text-[#506072]' : 'text-[#f4f7fa] font-medium'} truncate block">
                      ${t.title}
                    </span>
                    <span class="text-[10px] text-[#506072]">${t.category || 'General'}</span>
                  </div>
                </div>

                <div class="flex items-center space-x-3 flex-shrink-0">
                  <span class="px-2 py-0.5 rounded text-[10px] uppercase font-semibold ${priorityBadge}">
                    ${t.priority || 'medium'}
                  </span>
                  <button onclick="TasksView.deleteTask(${t.id})" class="text-[#506072] hover:text-[#ff334b] text-xs transition">
                    <i class="fa-solid fa-trash-can"></i>
                  </button>
                </div>
              </div>
            `;
          }).join("")}
        </div>
      </div>

      <!-- DEAD LETTER ALERT BANNER -->
      ${(() => {
        const rems = state.get("reminders") || [];
        const deadLetters = rems.filter(r => r.status === "DEAD_LETTER");
        if (deadLetters.length === 0) return "";
        return `
          <div class="mt-6 p-4 rounded bg-[#ff3366]/10 border border-[#ff3366]/40 flex items-start space-x-3 font-mono text-xs">
            <i class="fa-solid fa-triangle-exclamation text-lg text-[#ff3366] mt-0.5 animate-pulse"></i>
            <div class="flex-1">
              <div class="text-xs font-bold text-[#ff3366] uppercase">Telegram Alert Delivery Failure (Dead-Letter Queue)</div>
              <div class="text-[#f4f7fa] mt-1">
                ${deadLetters.map(d => `• <b>${d.title}</b>: ${d.error_message || "Delivery attempts failed."}`).join("<br/>")}
              </div>
            </div>
          </div>
        `;
      })()}

      <!-- SCHEDULED REMINDERS & TELEGRAM ALERTS -->
      <div class="mt-8 font-mono">
        <div class="flex items-center justify-between pb-3 border-b border-[#1d2630] mb-4">
          <div>
            <div class="flex items-center space-x-2">
              <span class="mono-label text-[#00f0ff]">DURABLE SCHEDULER</span>
              <span class="text-[#1d2630]">/</span>
              <span class="text-[10px] text-[#506072]">TELEGRAM DISPATCH ENGINE</span>
            </div>
            <h2 class="text-base font-bold text-[#f4f7fa] tracking-tight">SCHEDULED REMINDERS</h2>
          </div>
          <button onclick="document.getElementById('new-reminder-panel')?.classList.toggle('hidden')" class="px-3 py-1.5 rounded bg-[#00f0ff]/10 hover:bg-[#00f0ff]/20 text-[#00f0ff] border border-[#00f0ff]/30 text-xs font-mono transition flex items-center space-x-1.5">
            <i class="fa-solid fa-bell text-xs"></i>
            <span>Schedule Reminder</span>
          </button>
        </div>

        <!-- Quick Reminder Input Panel -->
        <div id="new-reminder-panel" class="hidden panel-aero p-4 mb-4 font-mono text-xs border-[#00f0ff]/40">
          <form onsubmit="TasksView.submitReminder(event)" class="grid grid-cols-1 md:grid-cols-3 gap-3">
            <div class="md:col-span-2">
              <label class="block text-[10px] text-[#506072] uppercase mb-1">Reminder Title / Alert Text</label>
              <input name="title" required placeholder="e.g. Inspect ESP32 UART communication" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none" />
            </div>
            <div>
              <label class="block text-[10px] text-[#506072] uppercase mb-1">Trigger In (Minutes)</label>
              <input name="minutes" type="number" min="1" max="10080" value="15" required class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none" />
            </div>
            <div class="md:col-span-3 flex justify-end space-x-2 pt-2">
              <button type="button" onclick="document.getElementById('new-reminder-panel').classList.add('hidden')" class="px-3 py-1 rounded bg-[#11161d] border border-[#1d2630] text-[#8b98a8]">Cancel</button>
              <button type="submit" class="px-4 py-1 rounded bg-[#00f0ff] text-[#07090c] font-bold">Schedule Alert</button>
            </div>
          </form>
        </div>

        <!-- Reminders List Table -->
        <div class="panel-aero overflow-hidden font-mono text-xs">
          <div class="p-3 bg-[#0d1117] border-b border-[#1d2630] flex items-center justify-between text-[10px] text-[#506072] uppercase">
            <span>Reminder Description</span>
            <span>Target Time & Delivery Status</span>
          </div>
          <div class="divide-y divide-[#1d2630]/60 max-h-[300px] overflow-y-auto">
            ${(() => {
              const rems = state.get("reminders") || [];
              if (rems.length === 0) {
                return '<div class="p-6 text-center text-[#506072]">No active reminders scheduled. Add via button above or Telegram.</div>';
              }
              return rems.map(r => {
                let badge = '<span class="px-1.5 py-0.5 rounded bg-[#11161d] text-[#8b98a8] border border-[#1d2630] text-[9px]">SCHEDULED</span>';
                if (r.status === "CONFIRMED") {
                  badge = `<span class="px-1.5 py-0.5 rounded bg-[#00e599]/20 text-[#00e599] border border-[#00e599]/40 text-[9px] font-bold">CONFIRMED (Msg #${r.telegram_message_id || 'OK'})</span>`;
                } else if (r.status === "PROCESSING" || r.status === "SENT") {
                  badge = '<span class="px-1.5 py-0.5 rounded bg-[#00f0ff]/20 text-[#00f0ff] border border-[#00f0ff]/40 text-[9px] font-bold animate-pulse">DISPATCHING</span>';
                } else if (r.status === "RETRYING") {
                  badge = `<span class="px-1.5 py-0.5 rounded bg-[#ffb800]/20 text-[#ffb800] border border-[#ffb800]/40 text-[9px] font-bold">RETRYING (${r.retry_count || 1}/3)</span>`;
                } else if (r.status === "DEAD_LETTER") {
                  badge = '<span class="px-1.5 py-0.5 rounded bg-[#ff3366]/20 text-[#ff3366] border border-[#ff3366]/40 text-[9px] font-bold">DEAD_LETTER</span>';
                }

                let timeDisplay = r.remind_time;
                try {
                  const d = new Date(r.remind_time);
                  timeDisplay = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) + ', ' + d.toLocaleDateString();
                } catch(e) {}

                return `
                  <div class="p-3 flex items-center justify-between hover:bg-[#11161d]/50 transition">
                    <div class="flex items-center space-x-3">
                      <i class="fa-solid fa-bell text-[#00f0ff] text-xs"></i>
                      <span class="text-[#f4f7fa] font-medium">${r.title}</span>
                    </div>
                    <div class="flex items-center space-x-3">
                      <span class="text-[11px] text-[#8b98a8]">${timeDisplay}</span>
                      <div>${badge}</div>
                      <button onclick="TasksView.deleteReminder(${r.id})" class="text-[#506072] hover:text-[#ff3366] transition p-1">
                        <i class="fa-solid fa-trash text-xs"></i>
                      </button>
                    </div>
                  </div>
                `;
              }).join("");
            })()}
          </div>
        </div>
      </div>
    `;
  },

  async toggleDone(id, isDone) {
    try {
      await API.updateTaskStatus(id, isDone ? "done" : "pending");
      AppShell.showToast(isDone ? "Task marked completed" : "Task reopened", "ok");
      if (window.app && window.app.refreshData) window.app.refreshData();
    } catch (e) {
      AppShell.showToast(e.message, "danger");
    }
  },

  async deleteTask(id) {
    if (!confirm("Delete task?")) return;
    try {
      await API.deleteTask(id);
      AppShell.showToast("Task deleted", "ok");
      if (window.app && window.app.refreshData) window.app.refreshData();
    } catch (e) {
      AppShell.showToast(e.message, "danger");
    }
  },

  async submitTask(e) {
    e.preventDefault();
    const fd = new FormData(e.target);
    const data = {
      title: fd.get("title"),
      priority: fd.get("priority"),
      category: fd.get("category")
    };

    try {
      await API.createTask(data);
      AppShell.showToast(`Queued deliverable: ${data.title}`, "ok");
      document.getElementById("new-task-panel")?.classList.add("hidden");
      e.target.reset();
      if (window.app && window.app.refreshData) window.app.refreshData();
    } catch (err) {
      AppShell.showToast(`Error: ${err.message}`, "danger");
    }
  },
  async submitReminder(e) {
    e.preventDefault();
    const form = e.target;
    const title = form.title.value.trim();
    const minutes = parseInt(form.minutes.value) || 15;
    if (!title) return;

    const triggerDt = new Date(Date.now() + minutes * 60000);
    try {
      await API.createReminder({
        title: title,
        remind_time: triggerDt.toISOString(),
        repeat: "none"
      });
      form.reset();
      document.getElementById('new-reminder-panel')?.classList.add('hidden');
      await window.app?.refreshData();
      TasksView.render();
    } catch (err) {
      alert(`Failed to schedule reminder: ${err.message}`);
    }
  },

  async deleteReminder(id) {
    if (!confirm(`Delete scheduled reminder #${id}?`)) return;
    try {
      await API.deleteReminder(id);
      await window.app?.refreshData();
      TasksView.render();
    } catch (err) {
      alert(`Failed to delete reminder: ${err.message}`);
    }
  },

};

window.TasksView = TasksView;
