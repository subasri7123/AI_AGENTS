// ==============================================================================
// OMNIAGENT: Configuration & Settings Modal Component
// ==============================================================================
class SettingsModal {
  static open() {
    let modal = document.getElementById("settings-modal");
    if (!modal) {
      modal = document.createElement("div");
      modal.id = "settings-modal";
      modal.className = "fixed inset-0 bg-black/75 backdrop-blur-sm z-50 flex items-center justify-center p-4 font-mono text-xs";
      document.body.appendChild(modal);
    }
    modal.classList.remove("hidden");

    API.getSettings().then(cfg => {
      modal.innerHTML = `
        <div class="w-full max-w-lg bg-[#0d1117] border border-[#2e3d4e] rounded-lg shadow-2xl overflow-hidden">
          <div class="p-4 border-b border-[#1d2630] flex items-center justify-between">
            <div class="flex items-center space-x-2">
              <i class="fa-solid fa-sliders text-[#00f0ff]"></i>
              <span class="font-bold text-sm text-[#f4f7fa]">SYSTEM CONFIGURATION</span>
            </div>
            <button onclick="SettingsModal.close()" class="text-[#506072] hover:text-[#f4f7fa]">✕</button>
          </div>

          <form onsubmit="SettingsModal.save(event)" class="p-5 space-y-4">
            <div>
              <label class="block text-[10px] text-[#506072] uppercase mb-1">Active LLM Engine</label>
              <select name="DEFAULT_LLM_PROVIDER" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none">
                <option value="gemini" ${cfg.default_llm_provider === 'gemini' ? 'selected' : ''}>Google Gemini (Primary Default)</option>
                <option value="groq" ${cfg.default_llm_provider === 'groq' ? 'selected' : ''}>Groq Cloud (Low Latency)</option>
                <option value="openrouter" ${cfg.default_llm_provider === 'openrouter' ? 'selected' : ''}>OpenRouter Gateway</option>
                <option value="ollama" ${cfg.default_llm_provider === 'ollama' ? 'selected' : ''}>Local Ollama (Offline Air-gapped)</option>
              </select>
            </div>

            <div>
              <label class="block text-[10px] text-[#506072] uppercase mb-1">Google Gemini API Key</label>
              <input name="GEMINI_API_KEY" type="password" value="${cfg.has_gemini_key ? '••••••••••••••••' : ''}" placeholder="Enter Gemini API key (or paste to update)" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none" />
              <span class="text-[9px] text-[#506072] mt-0.5 block">Get a free key from https://aistudio.google.com/app/apikey</span>
            </div>

            <div>
              <label class="block text-[10px] text-[#506072] uppercase mb-1">Telegram Bot Token</label>
              <input name="TELEGRAM_BOT_TOKEN" type="password" value="${cfg.has_telegram_token ? '••••••••••••••••' : ''}" placeholder="BotFather HTTP API token" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none" />
            </div>

            <div>
              <label class="block text-[10px] text-[#506072] uppercase mb-1">Authorized Telegram Chat ID</label>
              <input name="TELEGRAM_ALLOWED_CHAT_ID" value="${cfg.telegram_allowed_chat_id || ''}" placeholder="Leave blank to auto-bind on first message" class="w-full bg-[#11161d] border border-[#1d2630] rounded p-2 text-xs text-[#f4f7fa] outline-none" />
            </div>

            <div class="pt-3 border-t border-[#1d2630] flex justify-end space-x-2">
              <button type="button" onclick="SettingsModal.close()" class="px-3.5 py-1.5 rounded bg-[#11161d] border border-[#1d2630] text-[#8b98a8]">Cancel</button>
              <button type="submit" class="px-4 py-1.5 rounded bg-[#00f0ff] hover:bg-[#00f0ff]/90 text-[#07090c] font-bold">Save Configuration</button>
            </div>
          </form>
        </div>
      `;
    }).catch(e => {
      AppShell.showToast(`Error loading settings: ${e.message}`, "danger");
    });
  }

  static close() {
    const modal = document.getElementById("settings-modal");
    if (modal) modal.classList.add("hidden");
  }

  static async save(e) {
    e.preventDefault();
    const fd = new FormData(e.target);
    const data = {};
    for (const [k, v] of fd.entries()) {
      if (v && !v.startsWith("••")) data[k] = v;
    }

    try {
      await API.updateSettings(data);
      AppShell.showToast("Settings persisted to .env and active runtime", "ok");
      SettingsModal.close();
      if (window.app && window.app.refreshData) window.app.refreshData();
    } catch (err) {
      AppShell.showToast(err.message, "danger");
    }
  }
}

window.SettingsModal = SettingsModal;
