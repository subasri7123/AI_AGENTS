// ==============================================================================
// OMNIAGENT: Secure Cloud & Local Storage View
// ==============================================================================
window.FilesView = {
  render() {
    const stage = document.getElementById("view-stage");
    if (!stage) return;
    stage.innerHTML = `
      <div class="space-y-6">
        <!-- Header & Action Bar -->
        <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <div class="flex items-center space-x-2 text-xs font-mono text-[#00f0ff]">
              <i class="fa-solid fa-hard-drive"></i>
              <span>STORAGE_SUBSYSTEM // S3 & LOCAL NVMe</span>
            </div>
            <h1 class="text-2xl font-bold tracking-tight text-[#f4f7fa] mt-1">Cloud & Local Storage</h1>
            <p class="text-xs text-[#8b98a8] mt-0.5">Secure file repository with SHA-256 integrity verification and HITL deletion governance.</p>
          </div>
          <div class="flex items-center space-x-3">
            <button onclick="FilesView.openUploadModal()" class="px-3.5 py-1.5 rounded bg-[#00f0ff]/10 hover:bg-[#00f0ff]/20 text-[#00f0ff] border border-[#00f0ff]/30 text-xs font-mono transition flex items-center space-x-2">
              <i class="fa-solid fa-cloud-arrow-up"></i>
              <span>UPLOAD_FILE</span>
            </button>
            <button onclick="FilesView.refresh()" class="px-3 py-1.5 rounded bg-[#11161d] hover:bg-[#1d2630] text-[#8b98a8] hover:text-[#f4f7fa] border border-[#1d2630] text-xs font-mono transition flex items-center space-x-1.5">
              <i class="fa-solid fa-rotate"></i>
              <span>SYNC</span>
            </button>
          </div>
        </div>

        <!-- Metric Badges -->
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-3" id="files-metrics">
          <div class="bg-[#0d1117] border border-[#1d2630] rounded p-3">
            <div class="text-[10px] font-mono text-[#8b98a8] uppercase">Total Files</div>
            <div class="text-lg font-bold text-[#f4f7fa] font-mono mt-1" id="metric-total-files">--</div>
          </div>
          <div class="bg-[#0d1117] border border-[#1d2630] rounded p-3">
            <div class="text-[10px] font-mono text-[#8b98a8] uppercase">Storage Used</div>
            <div class="text-lg font-bold text-[#00f0ff] font-mono mt-1" id="metric-storage-size">--</div>
          </div>
          <div class="bg-[#0d1117] border border-[#1d2630] rounded p-3">
            <div class="text-[10px] font-mono text-[#8b98a8] uppercase">Backend Mode</div>
            <div class="text-lg font-bold text-[#00e676] font-mono mt-1" id="metric-storage-mode">LOCAL_NVME</div>
          </div>
          <div class="bg-[#0d1117] border border-[#1d2630] rounded p-3">
            <div class="text-[10px] font-mono text-[#8b98a8] uppercase">Integrity Status</div>
            <div class="text-lg font-bold text-[#f4f7fa] font-mono mt-1">SHA-256 VERIFIED</div>
          </div>
        </div>

        <!-- Filter Bar -->
        <div class="bg-[#0d1117] border border-[#1d2630] rounded p-3 flex flex-wrap items-center gap-3">
          <div class="flex-1 min-w-[200px] relative">
            <i class="fa-solid fa-magnifying-glass absolute left-3 top-2.5 text-xs text-[#8b98a8]"></i>
            <input 
              id="file-search-input" 
              type="text" 
              placeholder="Search by filename or project..." 
              oninput="FilesView.filterFiles()"
              class="w-full bg-[#11161d] border border-[#1d2630] rounded pl-8 pr-3 py-1.5 text-xs font-mono text-[#f4f7fa] focus:border-[#00f0ff] focus:outline-none" 
            />
          </div>
          <select id="file-project-filter" onchange="FilesView.filterFiles()" class="bg-[#11161d] border border-[#1d2630] rounded px-3 py-1.5 text-xs font-mono text-[#8b98a8] focus:border-[#00f0ff] focus:outline-none">
            <option value="">All Projects</option>
          </select>
        </div>

        <!-- Files Data Table -->
        <div class="bg-[#0d1117] border border-[#1d2630] rounded overflow-hidden">
          <div class="overflow-x-auto">
            <table class="w-full text-left text-xs">
              <thead class="bg-[#11161d] border-b border-[#1d2630] text-[#8b98a8] font-mono uppercase text-[10px]">
                <tr>
                  <th class="py-2.5 px-4">Filename</th>
                  <th class="py-2.5 px-3">Project</th>
                  <th class="py-2.5 px-3">Size</th>
                  <th class="py-2.5 px-3">Hash (SHA-256)</th>
                  <th class="py-2.5 px-3">Uploaded</th>
                  <th class="py-2.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody id="files-table-body" class="divide-y divide-[#1d2630]/60 font-mono text-[#f4f7fa]">
                <tr>
                  <td colspan="6" class="py-8 text-center text-[#8b98a8]">
                    <i class="fa-solid fa-circle-notch fa-spin mr-2"></i> Loading storage inventory...
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- Upload Modal (Hidden by default) -->
        <div id="file-upload-modal" class="hidden fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
          <div class="bg-[#0d1117] border border-[#1d2630] rounded-lg max-w-md w-full p-5 shadow-2xl space-y-4">
            <div class="flex items-center justify-between pb-3 border-b border-[#1d2630]">
              <div class="flex items-center space-x-2 text-xs font-mono text-[#00f0ff]">
                <i class="fa-solid fa-cloud-arrow-up"></i>
                <span>UPLOAD_FILE_TO_VAULT</span>
              </div>
              <button onclick="FilesView.closeUploadModal()" class="text-[#8b98a8] hover:text-[#f4f7fa]">
                <i class="fa-solid fa-xmark text-sm"></i>
              </button>
            </div>

            <div class="space-y-3 text-xs font-mono">
              <div>
                <label class="block text-[#8b98a8] mb-1">Select File (Max 50MB)</label>
                <input id="modal-file-input" type="file" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-[#f4f7fa] file:mr-3 file:py-1 file:px-2.5 file:rounded file:border-0 file:text-xs file:bg-[#00f0ff]/10 file:text-[#00f0ff]" />
              </div>
              <div>
                <label class="block text-[#8b98a8] mb-1">Project Association</label>
                <input id="modal-project-input" type="text" placeholder="e.g. Fault_Analyser or general" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-[#f4f7fa] focus:border-[#00f0ff] focus:outline-none" />
              </div>
            </div>

            <div id="modal-upload-status" class="hidden text-[11px] font-mono"></div>

            <div class="flex items-center justify-end space-x-2 pt-2 border-t border-[#1d2630]">
              <button onclick="FilesView.closeUploadModal()" class="px-3 py-1.5 rounded bg-[#11161d] hover:bg-[#1d2630] text-[#8b98a8] text-xs font-mono">Cancel</button>
              <button onclick="FilesView.executeUpload()" id="btn-submit-upload" class="px-4 py-1.5 rounded bg-[#00f0ff] hover:bg-[#00f0ff]/80 text-[#07090c] font-bold text-xs font-mono transition">
                <span>Upload</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    `;
    this.refresh();
  },

  async refresh() {
    try {
      const res = await API.getFiles();
      this.files = res.files || [];
      this.renderTable(this.files);
      this.updateMetrics(this.files);
      this.populateProjectFilter(this.files);
    } catch (err) {
      console.error("Failed to load files:", err);
      const tbody = document.getElementById("files-table-body");
      if (tbody) {
        tbody.innerHTML = `
          <tr>
            <td colspan="6" class="py-8 text-center text-[#ff3366]">
              <i class="fa-solid fa-triangle-exclamation mr-2"></i> Failed to connect to storage subsystem: ${err.message}
            </td>
          </tr>
        `;
      }
    }
  },

  renderTable(files) {
    const tbody = document.getElementById("files-table-body");
    if (!tbody) return;

    if (!files || files.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="6" class="py-12 text-center text-[#8b98a8]">
            <i class="fa-solid fa-folder-open text-2xl mb-2 text-[#1d2630]"></i>
            <div>No stored files found. Upload a file to populate the vault.</div>
          </td>
        </tr>
      `;
      return;
    }

    tbody.innerHTML = files.map(f => {
      const sizeStr = f.size_bytes > 1024 * 1024 
        ? `${(f.size_bytes / (1024 * 1024)).toFixed(2)} MB`
        : `${(f.size_bytes / 1024).toFixed(1)} KB`;
      const shortHash = f.file_hash ? f.file_hash.substring(0, 12) + "..." : "--";
      const icon = this.getFileIcon(f.filename);

      return `
        <tr class="hover:bg-[#11161d]/60 transition">
          <td class="py-2.5 px-4 flex items-center space-x-2.5">
            <i class="${icon} text-[#00f0ff] w-4"></i>
            <span class="font-medium text-[#f4f7fa]">${f.filename}</span>
          </td>
          <td class="py-2.5 px-3 text-[#8b98a8]">
            <span class="px-1.5 py-0.5 rounded bg-[#11161d] border border-[#1d2630] text-[10px]">
              ${f.project_name || "general"}
            </span>
          </td>
          <td class="py-2.5 px-3 text-[#8b98a8]">${sizeStr}</td>
          <td class="py-2.5 px-3 text-[#8b98a8] text-[11px] font-mono" title="${f.file_hash}">
            <code>${shortHash}</code>
          </td>
          <td class="py-2.5 px-3 text-[#8b98a8] text-[11px]">${f.created_at ? f.created_at.substring(0, 10) : "--"}</td>
          <td class="py-2.5 px-4 text-right space-x-2">
            <a href="/api/files/${f.id}/download" download class="inline-flex items-center px-2 py-1 rounded bg-[#11161d] hover:bg-[#1d2630] text-[#00f0ff] border border-[#1d2630] text-[11px]">
              <i class="fa-solid fa-download mr-1"></i> Download
            </a>
            <button onclick="FilesView.deleteFile(${f.id}, '${f.filename}')" class="inline-flex items-center px-2 py-1 rounded bg-[#ff3366]/10 hover:bg-[#ff3366]/20 text-[#ff3366] border border-[#ff3366]/30 text-[11px]">
              <i class="fa-solid fa-trash mr-1"></i> Delete
            </button>
          </td>
        </tr>
      `;
    }).join("");
  },

  getFileIcon(filename) {
    const ext = filename.split('.').pop().toLowerCase();
    switch (ext) {
      case 'pdf': return 'fa-solid fa-file-pdf';
      case 'png':
      case 'jpg':
      case 'jpeg': return 'fa-solid fa-file-image';
      case 'zip': return 'fa-solid fa-file-zipper';
      case 'csv': return 'fa-solid fa-file-csv';
      case 'json': return 'fa-solid fa-file-code';
      case 'kicad_sch':
      case 'kicad_pcb': return 'fa-solid fa-microchip';
      default: return 'fa-solid fa-file';
    }
  },

  updateMetrics(files) {
    const countElem = document.getElementById("metric-total-files");
    const sizeElem = document.getElementById("metric-storage-size");
    if (countElem) countElem.innerText = files.length;
    if (sizeElem) {
      const totalBytes = files.reduce((acc, f) => acc + (f.size_bytes || 0), 0);
      const str = totalBytes > 1024 * 1024 
        ? `${(totalBytes / (1024 * 1024)).toFixed(2)} MB`
        : `${(totalBytes / 1024).toFixed(1)} KB`;
      sizeElem.innerText = str;
    }
  },

  populateProjectFilter(files) {
    const filter = document.getElementById("file-project-filter");
    if (!filter) return;
    const projects = [...new Set(files.map(f => f.project_name).filter(Boolean))];
    const current = filter.value;
    filter.innerHTML = `<option value="">All Projects</option>` + projects.map(p => `<option value="${p}">${p}</option>`).join("");
    filter.value = current;
  },

  filterFiles() {
    if (!this.files) return;
    const q = (document.getElementById("file-search-input")?.value || "").toLowerCase();
    const proj = document.getElementById("file-project-filter")?.value || "";

    const filtered = this.files.filter(f => {
      const matchQ = !q || f.filename.toLowerCase().includes(q) || (f.project_name || "").toLowerCase().includes(q);
      const matchProj = !proj || f.project_name === proj;
      return matchQ && matchProj;
    });
    this.renderTable(filtered);
  },

  openUploadModal() {
    document.getElementById("file-upload-modal")?.classList.remove("hidden");
  },

  closeUploadModal() {
    document.getElementById("file-upload-modal")?.classList.add("hidden");
  },

  async executeUpload() {
    const fileInput = document.getElementById("modal-file-input");
    const projInput = document.getElementById("modal-project-input");
    const statusDiv = document.getElementById("modal-upload-status");
    const submitBtn = document.getElementById("btn-submit-upload");

    if (!fileInput.files.length) {
      alert("Please select a file to upload.");
      return;
    }

    const file = fileInput.files[0];
    const formData = new FormData();
    formData.append("file", file);
    if (projInput.value.trim()) {
      formData.append("project_name", projInput.value.trim());
    }

    try {
      submitBtn.disabled = true;
      submitBtn.innerText = "Uploading...";
      statusDiv.classList.remove("hidden");
      statusDiv.className = "text-[#00f0ff] text-[11px] font-mono";
      statusDiv.innerText = "Encrypting & transferring to storage backend...";

      const resp = await fetch("/api/files/upload", {
        method: "POST",
        body: formData
      });
      const data = await resp.json();

      if (!resp.ok) {
        throw new Error(data.detail || "Upload failed");
      }

      statusDiv.className = "text-[#00e676] text-[11px] font-mono";
      statusDiv.innerText = `Uploaded: ${data.file.filename} (${data.file.size_bytes}B)`;
      setTimeout(() => {
        FilesView.closeUploadModal();
        FilesView.refresh();
      }, 1000);
    } catch (err) {
      statusDiv.className = "text-[#ff3366] text-[11px] font-mono";
      statusDiv.innerText = `Error: ${err.message}`;
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerText = "Upload";
    }
  },

  async deleteFile(id, name) {
    if (!confirm(`Are you sure you want to delete '${name}'?\n\nThis is a Level 3 action protected by Human Approval governance.`)) {
      return;
    }

    try {
      const res = await API.deleteFile(id, false);
      if (res.approval_required) {
        alert(`Deletion of '${name}' requires approval!\n\nApproval Request #${res.approval_id} registered. Please navigate to the Approvals center to confirm.`);
      } else {
        alert(`File '${name}' deleted.`);
        await this.refresh();
      }
    } catch (err) {
      alert(`Deletion error: ${err.message}`);
    }
  }
};
