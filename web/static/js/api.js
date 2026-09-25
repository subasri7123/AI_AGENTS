// ==============================================================================
// OMNIAGENT: Unified Type-Safe API Client
// ==============================================================================
const API = {
  async request(endpoint, options = {}) {
    const correlationId = "web-" + Math.random().toString(36).substring(2, 10);
    const headers = {
      "Content-Type": "application/json",
      "X-Correlation-ID": correlationId,
      ...(options.headers || {})
    };

    try {
      const response = await fetch(endpoint, { ...options, headers });
      if (!response.ok) {
        const errorText = await response.text();
        let errorJson;
        try { errorJson = JSON.parse(errorText); } catch { }
        throw new Error(errorJson?.detail || errorText || `HTTP ${response.status}`);
      }
      const contentType = response.headers.get("content-type") || "";
      if (contentType.includes("application/json")) {
        return await response.json();
      }
      return await response.text();
    } catch (err) {
      console.error(`API Error on [${options.method || "GET"} ${endpoint}]:`, err);
      throw err;
    }
  },

  // Telemetry & Health
  getHealth: () => API.request("/api/health"),
  getMetrics: () => API.request("/metrics"),
  getPublicInfo: () => API.request("/api/public-info"),
  getSettings: () => API.request("/api/settings"),
  updateSettings: (data) => API.request("/api/settings", { method: "POST", body: JSON.stringify(data) }),

  // Engineering Projects & Workspaces
  getProjects: async () => {
    const res = await API.request("/api/work/projects");
    return Array.isArray(res) ? res : (res?.projects || []);
  },
  createProject: (data) => API.request("/api/work/projects", { method: "POST", body: JSON.stringify(data) }),
  deleteProject: (id) => API.request(`/api/work/projects/${id}`, { method: "DELETE" }),

  // Datasheets Vault
  getDatasheets: async () => {
    const res = await API.request("/api/work/datasheets");
    return Array.isArray(res) ? res : (res?.datasheets || []);
  },
  fetchDatasheet: (data) => API.request("/api/work/datasheets/fetch", { method: "POST", body: JSON.stringify(data) }),
  deleteDatasheet: (id) => API.request(`/api/work/datasheets/${id}`, { method: "DELETE" }),

  // Work Milestone Logs
  getWorkLogs: async (projectName) => {
    const res = await API.request(`/api/work/logs${projectName ? `?project_name=${encodeURIComponent(projectName)}` : ""}`);
    return Array.isArray(res) ? res : (res?.logs || []);
  },
  createWorkLog: (data) => API.request("/api/work/logs", { method: "POST", body: JSON.stringify(data) }),

  // Personal Tasks & Habits
  getTasks: async (status, category) => {
    const res = await API.request("/api/tasks");
    return Array.isArray(res) ? res : (res?.tasks || []);
  },
  createTask: (data) => API.request("/api/tasks", { method: "POST", body: JSON.stringify(data) }),
  updateTaskStatus: (id, status) => API.request(`/api/tasks/${id}`, { method: "PATCH", body: JSON.stringify({ status }) }),
  deleteTask: (id) => API.request(`/api/tasks/${id}`, { method: "DELETE" }),

  // Reminders & Notes
  getReminders: async () => {
    const res = await API.request("/api/reminders");
    return Array.isArray(res) ? res : (res?.reminders || []);
  },
  createReminder: (data) => API.request("/api/reminders", { method: "POST", body: JSON.stringify(data) }),
  deleteReminder: (id) => API.request(`/api/reminders/${id}`, { method: "DELETE" }),
  getNotes: async () => {
    const res = await API.request("/api/notes");
    return Array.isArray(res) ? res : (res?.notes || []);
  },
  createNote: (data) => API.request("/api/notes", { method: "POST", body: JSON.stringify(data) }),
  deleteNote: (id) => API.request(`/api/notes/${id}`, { method: "DELETE" }),

  // Finances & Health
  getFinances: async () => {
    const res = await API.request("/api/finances");
    return Array.isArray(res) ? res : (res?.transactions || []);
  },
  createFinance: (data) => API.request("/api/finances", { method: "POST", body: JSON.stringify(data) }),
  deleteFinance: (id) => API.request(`/api/finances/${id}`, { method: "DELETE" }),
  getProductivity: async () => {
    const res = await API.request("/api/productivity");
    return Array.isArray(res) ? res : (res?.logs || res?.history || []);
  },
  createProductivity: (data) => API.request("/api/productivity", { method: "POST", body: JSON.stringify(data) }),
  getHealthStats: async () => {
    const res = await API.request("/api/health-tracker");
    return (res && typeof res === "object") ? (res.today || res) : {};
  },
  addWater: (ml) => API.request("/api/health-tracker/water", { method: "POST", body: JSON.stringify({ amount_ml: ml }) }),
  getBriefing: () => API.request("/api/briefing"),

  // HITL Approvals & Background Jobs
  getPendingApprovals: async () => {
    const res = await API.request("/api/approvals/pending");
    return Array.isArray(res) ? res : (res?.pending || []);
  },
  approveRequest: (id) => API.request(`/api/approvals/${id}/approve`, { method: "POST" }),
  rejectRequest: (id) => API.request(`/api/approvals/${id}/reject`, { method: "POST" }),
  getJobs: (limit = 50) => API.request(`/api/jobs?limit=${limit}`),
  cancelJob: (id) => API.request(`/api/jobs/${id}/cancel`, { method: "POST" }),

  // Domain Events & Chat / ReAct
  getEvents: (limit = 50) => API.request(`/api/events?limit=${limit}`),
  sendChat: (message, agentId = "auto") => API.request("/api/chat", { method: "POST", body: JSON.stringify({ message, agent_id: agentId }) }),
  getChatHistory: (agentId = "auto") => API.request(`/api/chat/history?agent_id=${encodeURIComponent(agentId)}`),
  executeReAct: (prompt) => API.request("/api/react", { method: "POST", body: JSON.stringify({ prompt }) }),

  // Storage & Files Subsystem
  getFiles: (category, project_id) => {
    let url = "/api/files";
    const params = [];
    if (category) params.push("category=" + encodeURIComponent(category));
    if (project_id) params.push("project_id=" + encodeURIComponent(project_id));
    if (params.length) url += "?" + params.join("&");
    return API.request(url);
  },
  getFileMetadata: (id) => API.request("/api/files/" + id),
  deleteFile: (id, confirmLevel3 = false) => API.request("/api/files/" + id + "?confirm_level_3=" + confirmLevel3, { method: "DELETE" }),

  // Global News Radar
  getNews: (options = {}) => {
    const category = typeof options === "string" ? options : options.category;
    const limit = options.limit || 50;
    let url = "/api/news?limit=" + limit;
    if (category) url += "&category=" + encodeURIComponent(category);
    return API.request(url);
  },
  getNewsDigest: () => API.request("/api/news/digest"),
  getCriticalNews: () => API.request("/api/news/critical"),
  syncNews: () => API.request("/api/news/sync", { method: "POST" }),

  // Finance Summary & Activities
  getFinanceSummary: (period = "month") => API.request("/api/finance/summary?period=" + encodeURIComponent(period)),
  getActivities: (limit = 20) => API.request("/api/activities?limit=" + limit),
  logActivity: (data) => API.request("/api/activities", { method: "POST", body: JSON.stringify(data) }),

};

window.API = API;
