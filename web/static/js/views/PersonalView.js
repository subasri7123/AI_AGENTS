// ==============================================================================
// OMNIAGENT: Personal Operations (Executive Briefing, Finances, Habits)
// ==============================================================================
const PersonalView = {
  render() {
    const stage = document.getElementById("view-stage");
    if (!stage) return;

    const rawFinances = state.get("finances");
    const finances = Array.isArray(rawFinances) ? rawFinances : (rawFinances?.transactions || []);
    const rawHealth = state.get("health");
    const health = (rawHealth && typeof rawHealth === "object" && rawHealth.today) ? rawHealth.today : (rawHealth || {});
    const rawTasks = state.get("tasks");
    const tasks = Array.isArray(rawTasks) ? rawTasks : (rawTasks?.tasks || []);
    const pendingTasks = tasks.filter(t => t.status !== "done");

    // Financial balance calculations
    let totalIncome = 0;
    let totalExpenses = 0;
    finances.forEach(f => {
      const amt = parseFloat(f.amount) || 0;
      if (f.type === 'income') totalIncome += amt;
      else totalExpenses += amt;
    });
    const netBalance = totalIncome - totalExpenses;

    const waterMl = health.water_ml || 0;
    const waterPercent = Math.min(100, Math.round((waterMl / 2500) * 100));

    stage.innerHTML = `
      <!-- View Header -->
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6 font-mono pb-4 border-b border-[#1d2630]">
        <div>
          <div class="flex items-center space-x-2">
            <span class="mono-label text-[#00f0ff]">EXECUTIVE OPERATIONS & LIFE MANAGEMENT</span>
            <span class="text-[#1d2630]">/</span>
            <span class="text-[10px] text-[#506072]">HABITS · FOCUS · RUNWAY</span>
          </div>
          <h1 class="text-xl font-bold text-[#f4f7fa] tracking-tight">PERSONAL OPERATIONS</h1>
        </div>

        <button onclick="AICommandBar.execute('Generate morning executive briefing')" class="px-3.5 py-1.5 rounded bg-[#00f0ff] hover:bg-[#00f0ff]/90 text-[#07090c] text-xs font-mono font-bold transition flex items-center space-x-1.5">
          <i class="fa-solid fa-file-invoice text-xs"></i>
          <span>Instant Morning Briefing</span>
        </button>
      </div>

      <!-- Executive Morning Briefing Banner -->
      <div class="panel-aero p-5 mb-6 font-mono border-[#00f0ff]/40 bg-[#00f0ff]/5 space-y-3">
        <div class="flex items-center justify-between">
          <div class="flex items-center space-x-2 text-xs">
            <span class="status-led led-ok"></span>
            <span class="text-[#00f0ff] font-semibold uppercase">EXECUTIVE MORNING BRIEFING</span>
          </div>
          <span class="text-[10px] text-[#506072]">SCHEDULED DAILY AT 08:00 UTC</span>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div class="p-3 rounded bg-[#07090c] border border-[#1d2630]">
            <span class="text-[10px] text-[#506072] uppercase block mb-1">Priority Deliverables</span>
            <div class="text-base font-semibold text-[#f4f7fa]">${pendingTasks.length} Pending</div>
            <p class="text-[11px] text-[#8b98a8] mt-0.5">${pendingTasks[0]?.title || "Focus on deep hardware engineering"}</p>
          </div>
          <div class="p-3 rounded bg-[#07090c] border border-[#1d2630]">
            <span class="text-[10px] text-[#506072] uppercase block mb-1">Deep Focus Target</span>
            <div class="text-base font-semibold text-[#00e599]">4h 30m Target</div>
            <p class="text-[11px] text-[#8b98a8] mt-0.5">Firmware state-machine & KiCad routing</p>
          </div>
          <div class="p-3 rounded bg-[#07090c] border border-[#1d2630]">
            <span class="text-[10px] text-[#506072] uppercase block mb-1">Hydration Index</span>
            <div class="text-base font-semibold text-[#0070f3]">${waterMl} / 2500 ML</div>
            <p class="text-[11px] text-[#8b98a8] mt-0.5">${waterPercent}% of baseline operational target</p>
          </div>
        </div>
      </div>

      <!-- Main Columns: Left Finances, Right Habits & Focus -->
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 font-mono">
        <!-- Finances & Ledger (2 Cols) -->
        <div class="lg:col-span-2 space-y-4">
          <div class="flex items-center justify-between">
            <span class="mono-label">FINANCIAL RUNWAY & CASHFLOW</span>
            <button onclick="PersonalView.openFinanceModal()" class="text-xs text-[#00f0ff] hover:underline">+ Log Transaction</button>
          </div>

          <div class="grid grid-cols-3 gap-4">
            <div class="panel-aero p-3.5">
              <span class="text-[10px] text-[#506072] uppercase">Net Runway</span>
              <div class="text-lg font-semibold ${netBalance >= 0 ? 'text-[#00e599]' : 'text-[#ff334b]'} mt-1">$${netBalance.toLocaleString()}</div>
            </div>
            <div class="panel-aero p-3.5">
              <span class="text-[10px] text-[#506072] uppercase">Total Inflow</span>
              <div class="text-lg font-semibold text-[#00e599] mt-1">$${totalIncome.toLocaleString()}</div>
            </div>
            <div class="panel-aero p-3.5">
              <span class="text-[10px] text-[#506072] uppercase">Total Outflow</span>
              <div class="text-lg font-semibold text-[#ff334b] mt-1">$${totalExpenses.toLocaleString()}</div>
            </div>
          </div>

          <!-- Transaction Table -->
          <div class="panel-aero p-4 text-xs">
            <span class="mono-label block mb-3">RECENT TRANSACTIONS</span>
            <div class="space-y-2 max-h-72 overflow-y-auto">
              ${finances.length === 0 ? '<div class="text-[#506072] text-center py-4">No transactions recorded.</div>' : ""}
              ${finances.map(f => `
                <div class="flex items-center justify-between p-2 rounded bg-[#11161d] border border-[#1d2630]">
                  <div class="flex items-center space-x-2.5">
                    <span class="w-2 h-2 rounded-full ${f.type === 'income' ? 'bg-[#00e599]' : 'bg-[#ff334b]'}"></span>
                    <span class="text-[#f4f7fa] font-medium">${f.category || 'General'}</span>
                    <span class="text-[#506072] text-[11px]">${f.description || ''}</span>
                  </div>
                  <div class="flex items-center space-x-3">
                    <span class="font-semibold ${f.type === 'income' ? 'text-[#00e599]' : 'text-[#ff334b]'}">
                      ${f.type === 'income' ? '+' : '-'}$${parseFloat(f.amount).toFixed(2)}
                    </span>
                    <button onclick="PersonalView.deleteFinance(${f.id})" class="text-[#506072] hover:text-[#ff334b] text-[10px]">✕</button>
                  </div>
                </div>
              `).join("")}
            </div>
          </div>
        </div>

        <!-- Right: Hydration Quick Actions & Health Index (1 Col) -->
        <div class="space-y-4">
          <span class="mono-label">HYDRATION QUICK DIAL</span>
          <div class="panel-aero p-4 space-y-4 text-xs">
            <div class="text-center py-2">
              <div class="text-2xl font-bold text-[#0070f3]">${waterMl} ML</div>
              <span class="text-[10px] text-[#506072]">TARGET: 2500 ML</span>
              <div class="w-full bg-[#161d27] h-2 rounded-full mt-3 overflow-hidden">
                <div class="bg-[#0070f3] h-full transition-all duration-300" style="width: ${waterPercent}%"></div>
              </div>
            </div>

            <div class="grid grid-cols-2 gap-2 pt-2 border-t border-[#1d2630]">
              <button onclick="PersonalView.logWater(250)" class="p-2 rounded bg-[#11161d] hover:bg-[#161d27] border border-[#1d2630] text-[#0070f3] text-xs font-semibold transition">
                +250 ML
              </button>
              <button onclick="PersonalView.logWater(500)" class="p-2 rounded bg-[#11161d] hover:bg-[#161d27] border border-[#1d2630] text-[#0070f3] text-xs font-semibold transition">
                +500 ML
              </button>
            </div>
          </div>

          <!-- Telegram Voice Assistant Callout -->
          <div class="panel-aero p-4 text-xs border-[#0070f3]/30 bg-[#0070f3]/5 space-y-2">
            <div class="flex items-center space-x-2 text-[#0070f3]">
              <i class="fa-brands fa-telegram"></i>
              <span class="font-semibold uppercase">Hands-Free Logging</span>
            </div>
            <p class="text-[#8b98a8] text-[11px] leading-relaxed">
              Log expenses or water while at your electronics workbench via Telegram:
              <br/><code class="text-[#f4f7fa]">"Drank 250ml water"</code> or <code class="text-[#f4f7fa]">"Spent 45 on PCBs"</code>.
            </p>
          </div>
        </div>
      </div>
    `;
  },

  async logWater(ml) {
    try {
      await API.addWater(ml);
      AppShell.showToast(`Logged +${ml}ml water intake`, "ok");
      if (window.app && window.app.refreshData) window.app.refreshData();
    } catch (e) {
      AppShell.showToast(e.message, "danger");
    }
  },

  openFinanceModal() {
    const amtStr = prompt("Enter amount (e.g. 50):");
    if (!amtStr) return;
    const amt = parseFloat(amtStr);
    const category = prompt("Category (e.g. Hardware, Cloud, General):") || "General";
    const type = confirm("Is this INCOME? Click OK for Income, Cancel for Expense.") ? "income" : "expense";

    API.createFinance({ trans_type: type, amount: amt, category })
      .then(() => {
        AppShell.showToast("Transaction recorded", "ok");
        if (window.app && window.app.refreshData) window.app.refreshData();
      })
      .catch(e => AppShell.showToast(e.message, "danger"));
  },

  async deleteFinance(id) {
    if (!confirm("Delete transaction?")) return;
    try {
      await API.deleteFinance(id);
      AppShell.showToast("Transaction deleted", "ok");
      if (window.app && window.app.refreshData) window.app.refreshData();
    } catch (e) {
      AppShell.showToast(e.message, "danger");
    }
  }
};

window.PersonalView = PersonalView;
