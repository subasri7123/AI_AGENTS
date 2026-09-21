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
  }
};

window.TasksView = TasksView;
