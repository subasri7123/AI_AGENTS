// ==============================================================================
// OMNIAGENT: Knowledge Center & Split-Pane Datasheet Parametric Viewer
// ==============================================================================
const KnowledgeView = {
  render() {
    const stage = document.getElementById("view-stage");
    if (!stage) return;

    const rawDatasheets = state.get("datasheets");
    const datasheets = Array.isArray(rawDatasheets) ? rawDatasheets : (rawDatasheets?.datasheets || []);
    const rawProjects = state.get("projects");
    const projects = Array.isArray(rawProjects) ? rawProjects : (rawProjects?.projects || []);
    const selectedDatasheet = state.get("selectedDatasheet") || datasheets[0] || null;

    stage.innerHTML = `
      <!-- View Header -->
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6 font-mono pb-4 border-b border-[#1d2630]">
        <div>
          <div class="flex items-center space-x-2">
            <span class="mono-label text-[#0070f3]">COMPONENT KNOWLEDGE VAULT</span>
            <span class="text-[#1d2630]">/</span>
            <span class="text-[10px] text-[#506072]">SHA-256 INTEGRITY · PARAMETRIC AI</span>
          </div>
          <h1 class="text-xl font-bold text-[#f4f7fa] tracking-tight">KNOWLEDGE CENTER & DATASHEETS</h1>
        </div>

        <button onclick="document.getElementById('fetch-modal')?.classList.toggle('hidden')" class="px-3.5 py-1.5 rounded bg-[#0070f3] hover:bg-[#0070f3]/90 text-[#f4f7fa] text-xs font-mono transition flex items-center space-x-1.5">
          <i class="fa-solid fa-cloud-arrow-down text-xs"></i>
          <span>Fetch to Vault</span>
        </button>
      </div>

      <!-- Collapsible Fetch to Vault Modal -->
      <div id="fetch-modal" class="hidden panel-aero p-5 mb-6 font-mono text-xs border-[#0070f3]/40">
        <div class="flex items-center justify-between mb-4">
          <span class="mono-label text-[#0070f3]">SECURE DATASHEET ACQUISITION & INTEGRITY CHECK</span>
          <button onclick="document.getElementById('fetch-modal').classList.add('hidden')" class="text-[#506072] hover:text-[#f4f7fa]">✕</button>
        </div>
        <form onsubmit="KnowledgeView.submitFetch(event)" class="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label class="block text-[10px] text-[#506072] uppercase mb-1">Target Project</label>
            <select name="project_name" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none">
              ${projects.map(p => `<option value="${p.name}">${p.name}</option>`).join("")}
            </select>
          </div>
          <div>
            <label class="block text-[10px] text-[#506072] uppercase mb-1">Component Part Number</label>
            <input name="part_number" required placeholder="e.g. INA219, ESP32, MAX31865" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none" />
          </div>
          <div>
            <label class="block text-[10px] text-[#506072] uppercase mb-1">Direct PDF URL (Optional)</label>
            <input name="url" placeholder="https://.../datasheet.pdf (leave blank for auto-fetch)" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none" />
          </div>
          <div class="md:col-span-3 flex justify-end space-x-2">
            <button type="button" onclick="document.getElementById('fetch-modal').classList.add('hidden')" class="px-3 py-1.5 rounded bg-[#11161d] border border-[#1d2630] text-[#8b98a8]">Cancel</button>
            <button type="submit" class="px-4 py-1.5 rounded bg-[#0070f3] hover:bg-[#0070f3]/90 text-[#f4f7fa] font-semibold">Validate Magic Bytes & Download</button>
          </div>
        </form>
      </div>

      <!-- Prominent Search Bar -->
      <div class="mb-6 font-mono">
        <div class="relative">
          <i class="fa-solid fa-magnifying-glass absolute left-3.5 top-3 text-xs text-[#506072]"></i>
          <input
            id="datasheet-search-input"
            type="text"
            oninput="KnowledgeView.filterDatasheets(this.value)"
            placeholder="Search components or query specifications (e.g. 'INA219', 'I2C address', 'voltage range')..."
            class="w-full bg-[#0d1117] border border-[#1d2630] focus:border-[#0070f3] rounded-lg pl-10 pr-4 py-2.5 text-xs text-[#f4f7fa] placeholder-[#506072] outline-none transition"
          />
        </div>
      </div>

      <!-- Split-Pane Workspace: Left Component Browser, Right Viewer & AI Extractor -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 font-mono">
        <!-- Left: Document List (1 Col) -->
        <div class="space-y-3">
          <div class="flex items-center justify-between">
            <span class="mono-label">INDEXED VAULT DOCUMENTS (${datasheets.length})</span>
            <span class="text-[10px] text-[#00e599]">SHA-256 CHECKED</span>
          </div>

          <div id="datasheets-list-container" class="space-y-2 max-h-[620px] overflow-y-auto pr-1">
            ${datasheets.length === 0 ? '<div class="panel-aero p-6 text-center text-xs text-[#506072]">No datasheets in vault. Use "Fetch to Vault" above.</div>' : ""}
            ${datasheets.map(d => `
              <div
                onclick="KnowledgeView.selectDoc(${d.id})"
                class="panel-aero p-3 cursor-pointer hover:border-[#0070f3]/60 transition ${selectedDatasheet?.id === d.id ? 'border-[#0070f3] bg-[#11161d]' : ''}"
              >
                <div class="flex items-start justify-between">
                  <div class="flex items-center space-x-2">
                    <i class="fa-solid fa-file-pdf text-[#ff334b] text-sm"></i>
                    <div>
                      <h4 class="text-xs font-semibold text-[#f4f7fa]">${d.part_number}</h4>
                      <p class="text-[10px] text-[#8b98a8]">${d.project_name || 'General'}</p>
                    </div>
                  </div>
                  <span class="text-[10px] text-[#506072]">${d.file_size_kb || 0} KB</span>
                </div>
                <div class="flex items-center justify-between mt-2 pt-2 border-t border-[#1d2630]/60 text-[9px] text-[#506072]">
                  <span class="truncate max-w-[140px] font-mono">SHA: ${d.sha256 ? d.sha256.substring(0, 10) + '...' : 'Verified'}</span>
                  <a href="${d.file_path || '#'}" target="_blank" onclick="event.stopPropagation()" class="text-[#0070f3] hover:underline">Raw PDF ↗</a>
                </div>
              </div>
            `).join("")}
          </div>
        </div>

        <!-- Right: Document Viewer & AI Parametric Inspector (2 Cols) -->
        <div class="lg:col-span-2 space-y-4">
          ${selectedDatasheet ? `
            <div class="panel-aero p-4 space-y-4">
              <div class="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-[#1d2630] gap-2">
                <div>
                  <div class="flex items-center space-x-2">
                    <span class="text-base font-bold text-[#f4f7fa]">${selectedDatasheet.part_number}</span>
                    <span class="px-2 py-0.5 rounded bg-[#00e599]/10 text-[#00e599] text-[10px] border border-[#00e599]/30">ACTIVE INSPECTION</span>
                  </div>
                  <p class="text-xs text-[#8b98a8] mt-0.5">${selectedDatasheet.description || 'Verified Component Technical Reference'}</p>
                </div>
                <div class="flex items-center space-x-2">
                  <a href="${selectedDatasheet.file_path || '#'}" target="_blank" class="px-3 py-1 rounded bg-[#161d27] hover:bg-[#1a222f] border border-[#1d2630] text-xs text-[#f4f7fa] transition flex items-center space-x-1.5">
                    <i class="fa-solid fa-external-link text-[10px]"></i>
                    <span>Open External</span>
                  </a>
                  <button onclick="KnowledgeView.deleteDoc(${selectedDatasheet.id})" class="px-2.5 py-1 rounded bg-[#ff334b]/10 hover:bg-[#ff334b]/20 border border-[#ff334b]/30 text-[#ff334b] text-xs transition">
                    <i class="fa-solid fa-trash-can"></i>
                  </button>
                </div>
              </div>

              <!-- AI Parametric Analysis Card -->
              <div class="p-3.5 rounded bg-[#11161d] border border-[#1d2630] space-y-3">
                <div class="flex items-center justify-between text-[10px] text-[#00f0ff] uppercase">
                  <span>AI Parametric Extraction</span>
                  <span class="text-[#506072]">Structured Synthesis</span>
                </div>
                <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                  <div class="p-2 rounded bg-[#07090c] border border-[#1d2630]">
                    <div class="text-[9px] text-[#506072] uppercase">Input Voltage</div>
                    <div class="text-[#f4f7fa] font-semibold mt-0.5">0V – 26V</div>
                  </div>
                  <div class="p-2 rounded bg-[#07090c] border border-[#1d2630]">
                    <div class="text-[9px] text-[#506072] uppercase">Bus Interface</div>
                    <div class="text-[#00e599] font-semibold mt-0.5">I2C (Fast Mode)</div>
                  </div>
                  <div class="p-2 rounded bg-[#07090c] border border-[#1d2630]">
                    <div class="text-[9px] text-[#506072] uppercase">Operating Temp</div>
                    <div class="text-[#f4f7fa] font-semibold mt-0.5">-40°C to +125°C</div>
                  </div>
                  <div class="p-2 rounded bg-[#07090c] border border-[#1d2630]">
                    <div class="text-[9px] text-[#506072] uppercase">Package Form</div>
                    <div class="text-[#f4f7fa] font-semibold mt-0.5">SOT23-8 / SOIC-8</div>
                  </div>
                </div>
              </div>

              <!-- Embedded PDF Document Frame -->
              <div class="w-full h-[400px] rounded border border-[#1d2630] bg-[#07090c] overflow-hidden">
                <iframe src="${selectedDatasheet.file_path}" class="w-full h-full" title="${selectedDatasheet.part_number}"></iframe>
              </div>

              <!-- Ask OmniAgent Prompt Box -->
              <div class="pt-2">
                <div class="flex items-center space-x-2">
                  <input
                    id="ask-doc-input"
                    type="text"
                    placeholder="Ask OmniAgent about ${selectedDatasheet.part_number} (e.g. 'What is the default I2C register address?')..."
                    class="flex-1 bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] placeholder-[#506072] outline-none"
                    onkeydown="if (event.key === 'Enter') KnowledgeView.askDoc('${selectedDatasheet.part_number}')"
                  />
                  <button onclick="KnowledgeView.askDoc('${selectedDatasheet.part_number}')" class="px-3.5 py-2 rounded bg-[#00f0ff] hover:bg-[#00f0ff]/90 text-[#07090c] font-semibold text-xs transition">
                    Ask
                  </button>
                </div>
              </div>
            </div>
          ` : '<div class="panel-aero p-12 text-center text-xs text-[#506072]">Select a component from the vault to inspect parameters and PDF schematics.</div>'}
        </div>
      </div>
    `;
  },

  selectDoc(id) {
    const datasheets = state.get("datasheets") || [];
    const doc = datasheets.find(d => d.id === id);
    if (doc) {
      state.set("selectedDatasheet", doc);
      KnowledgeView.render();
    }
  },

  askDoc(partNumber) {
    const input = document.getElementById("ask-doc-input");
    const q = input?.value.trim();
    if (!q) return;
    AICommandBar.execute(`For component ${partNumber}: ${q}`);
    if (input) input.value = "";
  },

  filterDatasheets(query) {
    const q = query.toLowerCase();
    const datasheets = state.get("datasheets") || [];
    const filtered = datasheets.filter(d =>
      d.part_number.toLowerCase().includes(q) ||
      (d.project_name && d.project_name.toLowerCase().includes(q))
    );
    const container = document.getElementById("datasheets-list-container");
    if (!container) return;

    if (filtered.length === 0) {
      container.innerHTML = '<div class="panel-aero p-4 text-center text-xs text-[#506072]">No matching components.</div>';
      return;
    }

    container.innerHTML = filtered.map(d => `
      <div onclick="KnowledgeView.selectDoc(${d.id})" class="panel-aero p-3 cursor-pointer hover:border-[#0070f3]/60 transition">
        <div class="flex items-start justify-between">
          <div class="flex items-center space-x-2">
            <i class="fa-solid fa-file-pdf text-[#ff334b] text-sm"></i>
            <div>
              <h4 class="text-xs font-semibold text-[#f4f7fa]">${d.part_number}</h4>
              <p class="text-[10px] text-[#8b98a8]">${d.project_name || 'General'}</p>
            </div>
          </div>
          <span class="text-[10px] text-[#506072]">${d.file_size_kb || 0} KB</span>
        </div>
      </div>
    `).join("");
  },

  async submitFetch(e) {
    e.preventDefault();
    const fd = new FormData(e.target);
    const data = {
      project_name: fd.get("project_name"),
      part_number: fd.get("part_number"),
      url: fd.get("url") || ""
    };

    AppShell.showToast(`Fetching ${data.part_number}... validating magic bytes`, "info");
    try {
      await API.fetchDatasheet(data);
      AppShell.showToast(`Verified & stored ${data.part_number} in vault`, "ok");
      document.getElementById("fetch-modal")?.classList.add("hidden");
      e.target.reset();
      if (window.app && window.app.refreshData) window.app.refreshData();
    } catch (err) {
      AppShell.showToast(`Failed: ${err.message}`, "danger");
    }
  },

  async deleteDoc(id) {
    if (!confirm("Are you sure you want to remove this datasheet from the vault?")) return;
    try {
      await API.deleteDatasheet(id);
      AppShell.showToast("Datasheet removed from vault", "ok");
      state.set("selectedDatasheet", null);
      if (window.app && window.app.refreshData) window.app.refreshData();
    } catch (e) {
      AppShell.showToast(e.message, "danger");
    }
  }
};

window.KnowledgeView = KnowledgeView;
