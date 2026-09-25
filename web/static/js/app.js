// ==============================================================================
// OMNIAGENT: Master Application Router & State Orchestrator
// ==============================================================================
class Application {
  constructor() {
    this.routes = {
      overview: window.OverviewView,
      cockpit: window.OverviewView,
      projects: window.ProjectsView,
      engineering: window.EngineeringView,
      knowledge: window.KnowledgeView,
      tasks: window.TasksView,
      activity: window.ActivityView,
      approvals: window.ApprovalsView,
      personal: window.PersonalView,
      system: window.SystemView,
      agents: window.AgentsView,
      files: window.FilesView,
      news: window.NewsView
    };
  }

  async init() {
    console.log("Initializing OmniAgent OS v2.4...");
    // 1. Render AppShell Layout
    AppShell.render();

    // 2. Initialize Persistent Components
    AICommandBar.init();
    CommandPalette.init();

    // 3. Load Initial Datasets
    await this.refreshData();

    // 4. Handle Routing from URL hash or default to overview
    window.addEventListener("hashchange", () => this.handleHashChange());
    this.handleHashChange();

    // 5. Periodic background telemetry sync (every 20s)
    setInterval(() => this.backgroundSync(), 20000);
  }

  async refreshData() {
    try {
      const [health, projects, datasheets, workLogs, tasks, finances, healthStats, approvals, events, remindersData] = await Promise.all([
        API.getHealth().catch(e => ({})),
        API.getProjects().catch(e => []),
        API.getDatasheets().catch(e => []),
        API.getWorkLogs().catch(e => []),
        API.getTasks().catch(e => []),
        API.getFinances().catch(e => []),
        API.getHealthStats().catch(e => ({})),
        API.getPendingApprovals().catch(e => ({ pending: [] })),
        API.getEvents(50).catch(e => ({ events: [] })),
        API.getReminders().catch(e => ({ reminders: [] }))
      ]);

      state.update({
        telemetry: health,
        projects: projects || [],
        datasheets: datasheets || [],
        workLogs: workLogs || [],
        tasks: tasks || [],
        finances: finances || [],
        health: healthStats || {},
        approvals: approvals.pending || [],
        events: events.events || []
      });

      this.updateHeaderTelemetry();
    } catch (err) {
      console.warn("Background data sync warning:", err);
    }
  }

  async backgroundSync() {
    try {
      const [health, approvals] = await Promise.all([
        API.getHealth().catch(() => null),
        API.getPendingApprovals().catch(() => null)
      ]);

      if (health) state.set("telemetry", health);
      if (approvals) {
        state.set("approvals", approvals.pending || []);
        const badge = document.getElementById("nav-approvals-badge");
        if (badge) {
          const count = (approvals.pending || []).length;
          badge.textContent = count;
          badge.classList.toggle("hidden", count === 0);
        }
      }
      this.updateHeaderTelemetry();
    } catch (e) { }
  }

  updateHeaderTelemetry() {
    const telemetry = state.get("telemetry") || {};
    const engineEl = document.getElementById("top-engine-badge");
    if (engineEl) engineEl.textContent = telemetry.subsystems?.llm_provider?.toUpperCase() || "GEMINI";

    const queueEl = document.getElementById("top-queue-badge");
    if (queueEl) queueEl.textContent = `${telemetry.subsystems?.job_queue?.total_jobs || 0} PENDING`;

    const uptimeEl = document.getElementById("sidebar-uptime");
    if (uptimeEl) {
      const mins = Math.floor((telemetry.uptime_seconds || 0) / 60);
      uptimeEl.textContent = `UP ${mins}m`;
    }
  }

  navigate(viewName, params = {}) {
    if (window.AppShell && AppShell.toggleMobileSidebar) {
      AppShell.toggleMobileSidebar(false);
    }
    window.location.hash = viewName + (params.id ? `?id=${params.id}` : "");
  }

  handleHashChange() {
    const hash = window.location.hash.replace("#", "") || "overview";
    const [viewName, queryStr] = hash.split("?");
    const params = {};
    if (queryStr) {
      const qp = new URLSearchParams(queryStr);
      for (const [k, v] of qp.entries()) params[k] = v;
    }

    const view = this.routes[viewName] || this.routes.overview;
    state.set("currentView", viewName);

    // Update active state in sidebar
    document.querySelectorAll(".nav-btn").forEach(btn => {
      const target = btn.getAttribute("data-nav");
      if (target === viewName) {
        btn.classList.add("bg-[#11161d]", "text-[#00f0ff]", "border-l-2", "border-[#00f0ff]");
        btn.classList.remove("text-[#8b98a8]");
      } else {
        btn.classList.remove("bg-[#11161d]", "text-[#00f0ff]", "border-l-2", "border-[#00f0ff]");
        btn.classList.add("text-[#8b98a8]");
      }
    });

    // Update breadcrumbs
    const currentBreadcrumb = document.getElementById("view-breadcrumb-current");
    if (currentBreadcrumb) currentBreadcrumb.textContent = viewName.toUpperCase();

    // Render View with Error Boundary
    try {
      if (typeof view.render === "function") {
        view.render(params);
      } else {
        throw new Error(`View '${viewName}' does not implement render()`);
      }
    } catch (err) {
      console.error(`Error rendering view '${viewName}':`, err);
      const stage = document.getElementById("view-stage");
      if (stage) {
        stage.innerHTML = `
          <div class="panel-aero p-6 font-mono text-xs text-[#ff334b] border-[#ff334b]/40">
            <div class="font-bold text-sm mb-2"><i class="fa-solid fa-triangle-exclamation mr-2"></i> Error Rendering View '${viewName}'</div>
            <p class="text-[#f4f7fa]">${err.message}</p>
            <div class="mt-4 flex space-x-3">
              <button onclick="window.app.refreshData().then(() => window.app.handleHashChange())" class="px-3 py-1.5 rounded bg-[#00f0ff]/10 text-[#00f0ff] border border-[#00f0ff]/30">Retry Sync</button>
              <button onclick="window.location.hash='overview'" class="px-3 py-1.5 rounded bg-[#11161d] text-[#8b98a8] border border-[#1d2630]">Go to Cockpit</button>
            </div>
          </div>
        `;
      }
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
}

document.addEventListener("DOMContentLoaded", () => {
  window.app = new Application();
  window.router = window.app;
  window.app.init();
});
