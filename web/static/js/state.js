// ==============================================================================
// OMNIAGENT: Reactive Application State Store
// ==============================================================================
class AppState {
  constructor() {
    this._listeners = new Map();
    this.data = {
      currentView: "overview",
      projects: [],
      activeProject: null,
      datasheets: [],
      workLogs: [],
      tasks: [],
      finances: [],
      reminders: [],
      notes: [],
      productivity: [],
      health: {},
      approvals: [],
      events: [],
      jobs: [],
      telemetry: {
        status: "healthy",
        uptime_seconds: 0,
        agents: ["Personal Activities Agent", "Work, PCB & Firmware Agent"],
        subsystems: { database: "online", job_queue: {}, telegram_bot: "polling", llm_provider: "gemini" }
      },
      settings: {
        default_llm_provider: "gemini",
        gemini_model: "gemini-3.5-flash-lite",
        user_name: "Gowtham"
      },
      activeAgent: "auto",
      isAIExecuting: false,
      commandPaletteOpen: false
    };
  }

  get(key) {
    return this.data[key];
  }

  set(key, val) {
    this.data[key] = val;
    this._notify(key, val);
  }

  update(patch) {
    for (const [k, v] of Object.entries(patch)) {
      this.data[k] = v;
      this._notify(k, v);
    }
  }

  subscribe(key, callback) {
    if (!this._listeners.has(key)) {
      this._listeners.set(key, new Set());
    }
    this._listeners.get(key).add(callback);
    return () => this._listeners.get(key)?.delete(callback);
  }

  _notify(key, val) {
    const subs = this._listeners.get(key);
    if (subs) {
      subs.forEach(cb => {
        try { cb(val); } catch (e) { console.error(`Subscriber error on [${key}]:`, e); }
      });
    }
    const allSubs = this._listeners.get("*");
    if (allSubs) {
      allSubs.forEach(cb => {
        try { cb(key, val); } catch (e) { console.error(`Wildcard subscriber error:`, e); }
      });
    }
  }
}

window.state = new AppState();
