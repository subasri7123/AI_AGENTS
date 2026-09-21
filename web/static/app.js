// ==============================================================================
// GOWTHAM OS / MACHINTELL - Enterprise Application JavaScript
// ==============================================================================

// Application State
let currentTab = 'cockpit';
let selectedAgent = 'auto';
let tasksList = [];
let remindersList = [];
let notesList = [];
let financesList = [];
let workProjects = [];
let datasheetsList = [];
let workLogs = [];
let financeSummary = { total_income: 0, total_expenses: 0, net_balance: 0 };
let currentFinanceFilter = 'all';

// Boot Initializer
document.addEventListener('DOMContentLoaded', () => {
  loadSystemTelemetry();
  loadAllData();
});

async function loadAllData() {
  await Promise.all([
    loadWorkHub(),
    loadFinances(),
    loadProductivity(),
    loadHealthStats(),
    loadTasks(),
    loadReminders(),
    loadNotes(),
  ]);
  updateCockpitKPIs();
}

// ------------------------------------------------------------------------------
// Navigation & Tab Switching
// ------------------------------------------------------------------------------
function switchTab(tabId) {
  currentTab = tabId;
  document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
  const target = document.getElementById(`tab-${tabId}`);
  if (target) target.classList.remove('hidden');

  document.querySelectorAll('.nav-tab').forEach(btn => btn.classList.remove('active'));
  const btn = document.getElementById(`tab-btn-${tabId}`);
  if (btn) btn.classList.add('active');

  if (tabId === 'cockpit') updateCockpitKPIs();
  if (tabId === 'work') loadWorkHub();
  if (tabId === 'finances') loadFinances();
  if (tabId === 'productivity') loadProductivity();
  if (tabId === 'tasks') { loadTasks(); loadReminders(); loadNotes(); }
}

function changeActiveAgent(val) {
  selectedAgent = val;
  const title = document.getElementById('chat-header-title');
  if (val === 'work_agent') {
    title.innerText = 'Hardware & Firmware Agent (PCB / Embedded)';
  } else if (val === 'personal_agent') {
    title.innerText = 'Personal Operations Agent (Finances / Schedule)';
  } else {
    title.innerText = 'Unified Multi-Agent Console (Dynamic Routing)';
  }
}

// ------------------------------------------------------------------------------
// System Telemetry & Header
// ------------------------------------------------------------------------------
async function loadSystemTelemetry() {
  try {
    const res = await fetch('/api/settings');
    const data = await res.json();
    
    const engineEl = document.getElementById('header-ai-engine');
    if (data.default_llm_provider === 'gemini') {
      engineEl.innerText = data.has_gemini_key ? 'Google Gemini 2.0' : 'Gemini (Key Setup)';
    } else {
      engineEl.innerText = data.default_llm_provider.toUpperCase();
    }

    const tgText = document.getElementById('header-telegram-text');
    const tgBtn = document.getElementById('header-telegram-btn');
    if (data.telegram_bot_username) {
      tgText.innerText = `@${data.telegram_bot_username}`;
      tgBtn.href = `https://t.me/${data.telegram_bot_username}`;
    }
  } catch (e) {
    console.error('Failed to load telemetry', e);
  }
}

// ------------------------------------------------------------------------------
// Cockpit Overview KPIs
// ------------------------------------------------------------------------------
function updateCockpitKPIs() {
  // 1. Finances
  const net = financeSummary.net_balance || 0;
  const inc = financeSummary.total_income || 0;
  const exp = financeSummary.total_expenses || 0;
  
  const balEl = document.getElementById('kpi-balance');
  if (balEl) {
    balEl.innerText = `₹ ${net.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`;
    balEl.className = `text-2xl font-semibold num-mono ${net >= 0 ? 'text-white' : 'text-rose-400'}`;
  }
  const incEl = document.getElementById('kpi-income');
  if (incEl) incEl.innerText = `+₹ ${inc.toLocaleString('en-IN')}`;
  const expEl = document.getElementById('kpi-expense');
  if (expEl) expEl.innerText = `-₹ ${exp.toLocaleString('en-IN')}`;

  // 2. Projects
  const pCount = document.getElementById('kpi-projects-count');
  if (pCount) pCount.innerText = `${workProjects.length} Active`;
  const pName = document.getElementById('kpi-project-name');
  if (pName && workProjects.length > 0) pName.innerText = `${workProjects[0].name} (${workProjects[0].mcu_chip || 'Hardware'})`;

  // 3. Recent logs
  const logsEl = document.getElementById('cockpit-recent-logs');
  if (logsEl) {
    if (workLogs.length === 0) {
      logsEl.innerHTML = '<p class="text-slate-500 text-xs">No recent engineering milestones logged.</p>';
    } else {
      logsEl.innerHTML = workLogs.slice(0, 3).map(l => `
        <div class="flex items-center justify-between p-2 rounded bg-[#0d121a] border border-white/[0.04]">
          <div class="flex items-center space-x-2">
            <span class="badge ${l.log_type === 'firmware' ? 'badge-blue' : l.log_type === 'pcb' ? 'badge-amber' : 'badge-slate'} uppercase text-[10px]">${l.log_type}</span>
            <span class="text-slate-200 font-medium">${l.title}</span>
          </div>
          <span class="text-slate-500 font-mono text-[11px]">${(l.created_at || '').substring(0, 10)}</span>
        </div>
      `).join('');
    }
  }
}

// ------------------------------------------------------------------------------
// Hardware & Engineering (Work Hub)
// ------------------------------------------------------------------------------
async function loadWorkHub() {
  await Promise.all([loadWorkProjects(), loadDatasheets(), loadWorkLogs()]);
}

async function loadWorkProjects() {
  try {
    const res = await fetch('/api/work/projects');
    const data = await res.json();
    workProjects = data.projects || [];
    
    const countBadge = document.getElementById('work-proj-count');
    if (countBadge) countBadge.innerText = `${workProjects.length} Proj`;

    const container = document.getElementById('work-projects-list');
    if (!container) return;

    if (workProjects.length === 0) {
      container.innerHTML = '<p class="text-xs text-slate-500 col-span-3 py-6 text-center">No projects registered.</p>';
      return;
    }

    container.innerHTML = workProjects.map(p => `
      <div class="p-4 rounded-lg bg-[#111622] border border-white/[0.07] card-hover flex flex-col justify-between space-y-3">
        <div>
          <div class="flex items-start justify-between">
            <div>
              <h4 class="font-semibold text-sm text-white">${p.name}</h4>
              <span class="badge badge-blue mt-1 uppercase text-[10px]">${p.status || 'Active'}</span>
            </div>
            <button onclick="deleteWorkProject(${p.id})" class="text-slate-500 hover:text-rose-400 text-xs p-1" title="Delete Project">
              <i class="fa-regular fa-trash-can"></i>
            </button>
          </div>
          <p class="text-xs text-slate-400 mt-2">${p.description || 'Hardware, PCB & Firmware workspace'}</p>
        </div>
        <div class="pt-2.5 border-t border-white/[0.05] grid grid-cols-3 gap-2 text-[11px]">
          <div><span class="text-slate-500 block">MCU:</span><span class="font-mono text-slate-200">${p.mcu_chip || 'ESP32'}</span></div>
          <div><span class="text-slate-500 block">PCB:</span><span class="font-mono text-slate-200">${p.pcb_revision || 'v1.0'}</span></div>
          <div><span class="text-slate-500 block">Firmware:</span><span class="font-mono text-slate-200">${p.firmware_version || 'v1.0'}</span></div>
        </div>
      </div>
    `).join('');
  } catch (e) {
    console.error('Failed to load projects', e);
  }
}

async function loadDatasheets() {
  try {
    const res = await fetch('/api/work/datasheets');
    const data = await res.json();
    datasheetsList = data.datasheets || [];
    renderDatasheetsTable(datasheetsList);
  } catch (e) {
    console.error('Failed to load datasheets', e);
  }
}

function renderDatasheetsTable(list) {
  const tbody = document.getElementById('datasheets-tbody');
  if (!tbody) return;

  if (list.length === 0) {
    tbody.innerHTML = '<tr><td colspan="6" class="text-center py-6 text-slate-500 text-xs">No datasheets in vault. Click "Fetch Datasheet" to download and archive components.</td></tr>';
    return;
  }

  tbody.innerHTML = list.map(ds => `
    <tr>
      <td class="font-semibold text-white font-mono flex items-center space-x-2">
        <i class="fa-solid fa-file-pdf text-rose-400 text-xs"></i>
        <span>${ds.part_number}</span>
      </td>
      <td><span class="badge badge-slate">${ds.project_name}</span></td>
      <td class="text-slate-300">${ds.description || ds.file_name}</td>
      <td class="num-mono text-slate-400">${ds.file_size_kb || 0} KB</td>
      <td class="text-slate-500 text-xs font-mono truncate max-w-xs">data/projects/${ds.project_name}/datasheets/</td>
      <td class="text-right space-x-2">
        <a href="/datasheets/${ds.project_name}/${ds.file_name}" target="_blank" class="px-2.5 py-1 text-xs font-medium rounded bg-blue-600/15 hover:bg-blue-600/25 text-blue-400 border border-blue-500/30 transition inline-flex items-center space-x-1">
          <i class="fa-solid fa-eye text-[10px]"></i>
          <span>View PDF</span>
        </a>
        <button onclick="deleteDatasheet(${ds.id})" class="text-slate-500 hover:text-rose-400 text-xs p-1" title="Delete">
          <i class="fa-regular fa-trash-can"></i>
        </button>
      </td>
    </tr>
  `).join('');
}

function filterDatasheets(query) {
  const q = query.toLowerCase().trim();
  if (!q) {
    renderDatasheetsTable(datasheetsList);
    return;
  }
  const filtered = datasheetsList.filter(ds => 
    (ds.part_number || '').toLowerCase().includes(q) || 
    (ds.project_name || '').toLowerCase().includes(q) ||
    (ds.description || '').toLowerCase().includes(q)
  );
  renderDatasheetsTable(filtered);
}

async function submitFetchDatasheet(e) {
  e.preventDefault();
  const part = document.getElementById('fetch-ds-part').value.trim();
  const project = document.getElementById('fetch-ds-project').value.trim();
  const btn = document.getElementById('fetch-ds-submit-btn');

  btn.disabled = true;
  btn.innerText = 'Searching & Downloading...';

  try {
    const res = await fetch('/api/work/datasheets/fetch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ part_number: part, project_name: project })
    });
    const data = await res.json();
    if (res.ok) {
      alert(`Success: Datasheet for ${part} secured in project ${project}!`);
      closeModal('modal-fetch-ds');
      loadDatasheets();
    } else {
      alert(`Download notice: ${data.detail || 'Could not locate official direct PDF stream.'}`);
    }
  } catch (err) {
    alert('Error fetching datasheet: ' + err);
  } finally {
    btn.disabled = false;
    btn.innerText = 'Download & Secure';
  }
}

async function deleteDatasheet(id) {
  if (!confirm('Remove this datasheet from vault?')) return;
  try {
    await fetch(`/api/work/datasheets/${id}`, { method: 'DELETE' });
    loadDatasheets();
  } catch (e) {
    console.error(e);
  }
}

async function createWorkProject(e) {
  e.preventDefault();
  const name = document.getElementById('new-proj-name').value.trim();
  const desc = document.getElementById('new-proj-desc').value.trim();
  const mcu = document.getElementById('new-proj-mcu').value.trim();

  try {
    await fetch('/api/work/projects', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, description: desc, mcu_chip: mcu, pcb_revision: 'v1.0', firmware_version: 'v0.1' })
    });
    closeModal('modal-new-work-project');
    loadWorkProjects();
    updateCockpitKPIs();
  } catch (err) {
    console.error(err);
  }
}

async function deleteWorkProject(id) {
  if (!confirm('Delete this project workspace?')) return;
  try {
    await fetch(`/api/work/projects/${id}`, { method: 'DELETE' });
    loadWorkProjects();
    updateCockpitKPIs();
  } catch (e) {
    console.error(e);
  }
}

async function loadWorkLogs() {
  try {
    const res = await fetch('/api/work/logs');
    const data = await res.json();
    workLogs = data.logs || [];

    const container = document.getElementById('work-logs-container');
    if (!container) return;

    if (workLogs.length === 0) {
      container.innerHTML = '<p class="text-xs text-slate-500 py-4">No engineering milestones logged yet.</p>';
      return;
    }

    container.innerHTML = workLogs.map(l => `
      <div class="p-3 rounded-md bg-[#0d121a] border border-white/[0.04] flex items-start justify-between">
        <div class="space-y-1">
          <div class="flex items-center space-x-2">
            <span class="badge ${l.log_type === 'firmware' ? 'badge-blue' : l.log_type === 'pcb' ? 'badge-amber' : 'badge-slate'} uppercase text-[10px]">${l.log_type}</span>
            <span class="font-semibold text-slate-200 text-xs">${l.title}</span>
            <span class="text-slate-500 text-[11px]">• ${l.project_name}</span>
          </div>
          ${l.details ? `<p class="text-slate-400 text-xs pl-1">${l.details}</p>` : ''}
        </div>
        <span class="text-slate-500 font-mono text-[11px] flex-shrink-0">${(l.created_at || '').substring(0, 16)}</span>
      </div>
    `).join('');
  } catch (e) {
    console.error('Failed to load work logs', e);
  }
}

async function submitLogWork(e) {
  e.preventDefault();
  const project = document.getElementById('log-work-project').value.trim();
  const type = document.getElementById('log-work-type').value;
  const title = document.getElementById('log-work-title').value.trim();

  try {
    await fetch('/api/work/logs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ project_name: project, log_type: type, title, details: '' })
    });
    closeModal('modal-log-work');
    loadWorkLogs();
    updateCockpitKPIs();
  } catch (err) {
    console.error(err);
  }
}

// ------------------------------------------------------------------------------
// Financial Ledger
// ------------------------------------------------------------------------------
async function loadFinances() {
  try {
    const res = await fetch('/api/finances');
    const data = await res.json();
    financesList = data.transactions || [];
    financeSummary = data.summary || { total_income: 0, total_expenses: 0, net_balance: 0 };

    document.getElementById('fin-total-income').innerText = `₹ ${(financeSummary.total_income || 0).toLocaleString('en-IN', { minimumFractionDigits: 2 })}`;
    document.getElementById('fin-total-expense').innerText = `₹ ${(financeSummary.total_expenses || 0).toLocaleString('en-IN', { minimumFractionDigits: 2 })}`;
    
    const netEl = document.getElementById('fin-net-balance');
    const net = financeSummary.net_balance || 0;
    netEl.innerText = `₹ ${net.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`;
    netEl.className = `text-xl font-semibold num-mono ${net >= 0 ? 'text-emerald-400' : 'text-rose-400'}`;

    renderFinanceTable(currentFinanceFilter);
    updateCockpitKPIs();
  } catch (e) {
    console.error('Failed to load finances', e);
  }
}

function filterFinanceTable(filter) {
  currentFinanceFilter = filter;
  ['all', 'income', 'expense'].forEach(f => {
    const btn = document.getElementById(`fin-filter-${f}`);
    if (btn) {
      if (f === filter) {
        btn.className = 'px-2.5 py-1 rounded bg-slate-800 text-slate-200';
      } else {
        btn.className = 'px-2.5 py-1 rounded hover:bg-slate-800 text-slate-400';
      }
    }
  });
  renderFinanceTable(filter);
}

function renderFinanceTable(filter) {
  const tbody = document.getElementById('finance-tbody');
  if (!tbody) return;

  let list = financesList;
  if (filter !== 'all') {
    list = list.filter(t => t.type === filter);
  }

  if (list.length === 0) {
    tbody.innerHTML = '<tr><td colspan="6" class="text-center py-6 text-slate-500 text-xs">No transactions recorded yet.</td></tr>';
    return;
  }

  tbody.innerHTML = list.map(t => {
    const isInc = t.type === 'income';
    return `
      <tr>
        <td class="font-mono text-slate-400 text-xs">${(t.date || '').substring(0, 10)}</td>
        <td><span class="badge ${isInc ? 'badge-green' : 'badge-red'} uppercase text-[10px]">${t.type}</span></td>
        <td><span class="badge badge-slate">${t.category || 'General'}</span></td>
        <td class="text-slate-200 font-medium">${t.description}</td>
        <td class="text-right num-mono font-semibold ${isInc ? 'text-emerald-400' : 'text-rose-400'}">
          ${isInc ? '+' : '-'} ₹ ${Number(t.amount).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
        </td>
        <td class="text-right">
          <button onclick="deleteFinance(${t.id})" class="text-slate-500 hover:text-rose-400 text-xs p-1" title="Delete">
            <i class="fa-regular fa-trash-can"></i>
          </button>
        </td>
      </tr>
    `;
  }).join('');
}

function openFinanceModal(type) {
  document.getElementById('trans-type').value = type;
  document.getElementById('finance-modal-title').innerText = type === 'income' ? 'Record Inflow (Income)' : 'Record Outflow (Expense)';
  const btn = document.getElementById('finance-submit-btn');
  btn.className = type === 'income' ? 'px-3 py-1.5 rounded bg-emerald-600 text-white font-medium' : 'px-3 py-1.5 rounded bg-rose-600 text-white font-medium';
  openModal('modal-finance');
}

async function submitTransaction(e) {
  e.preventDefault();
  const type = document.getElementById('trans-type').value;
  const amount = parseFloat(document.getElementById('trans-amount').value);
  const description = document.getElementById('trans-desc').value.trim();
  const category = document.getElementById('trans-category').value;

  try {
    await fetch('/api/finances', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ type, amount, description, category })
    });
    closeModal('modal-finance');
    document.getElementById('trans-amount').value = '';
    document.getElementById('trans-desc').value = '';
    loadFinances();
  } catch (err) {
    console.error(err);
  }
}

async function deleteFinance(id) {
  if (!confirm('Delete this transaction?')) return;
  try {
    await fetch(`/api/finances/${id}`, { method: 'DELETE' });
    loadFinances();
  } catch (e) {
    console.error(e);
  }
}

// ------------------------------------------------------------------------------
// Productivity & Health
// ------------------------------------------------------------------------------
async function loadProductivity() {
  try {
    const res = await fetch('/api/productivity');
    const data = await res.json();
    const sum = data.summary || { today_productive: 0, today_screen: 0, ratio_percent: 0 };
    
    const focusHours = sum.today_productive || 0;
    const screenHours = sum.today_screen || 0;

    document.getElementById('prod-focus-val').innerText = `${focusHours} hrs`;
    document.getElementById('prod-screen-val').innerText = `${screenHours} hrs`;
    document.getElementById('kpi-focus-ratio').innerText = `${focusHours} hrs`;
    document.getElementById('kpi-focus-hours').innerText = `${focusHours}h`;
    document.getElementById('kpi-screen-hours').innerText = `${screenHours}h`;

    const total = focusHours + screenHours || 1;
    const fPercent = Math.min(100, Math.round((focusHours / total) * 100));
    const sPercent = Math.min(100, Math.round((screenHours / total) * 100));

    document.getElementById('prod-focus-bar').style.width = `${fPercent}%`;
    document.getElementById('prod-screen-bar').style.width = `${sPercent}%`;

    const logsContainer = document.getElementById('prod-logs-container');
    if (logsContainer && data.logs) {
      if (data.logs.length === 0) {
        logsContainer.innerHTML = '<p class="text-slate-500">No sessions recorded today.</p>';
      } else {
        logsContainer.innerHTML = data.logs.slice(0, 3).map(l => `
          <div class="flex justify-between p-2 rounded bg-[#0d121a] border border-white/[0.04]">
            <span class="text-slate-300">${l.category || 'Deep Work'}</span>
            <span class="num-mono text-blue-400 font-medium">${l.productive_hours}h focus / ${l.screen_time_hours}h screen</span>
          </div>
        `).join('');
      }
    }
  } catch (e) {
    console.error('Failed to load productivity', e);
  }
}

async function submitProductivity(e) {
  e.preventDefault();
  const productive_hours = parseFloat(document.getElementById('prod-input-hours').value) || 0;
  const screen_time_hours = parseFloat(document.getElementById('prod-input-screen').value) || 0;
  const category = document.getElementById('prod-input-cat').value.trim() || 'Engineering Focus';

  try {
    await fetch('/api/productivity', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ productive_hours, screen_time_hours, category })
    });
    closeModal('modal-productivity');
    loadProductivity();
  } catch (err) {
    console.error(err);
  }
}

async function loadHealthStats() {
  try {
    const res = await fetch('/api/health-tracker');
    const data = await res.json();
    const today = data.today || { water_ml: 0, sleep_hours: 0, workout_minutes: 0 };

    document.getElementById('health-water-display').innerText = `${today.water_ml || 0} ml`;
    document.getElementById('kpi-hydration').innerText = `${today.water_ml || 0} ml`;
    document.getElementById('health-sleep-display').innerText = `${today.sleep_hours || 0} hrs`;
    document.getElementById('health-workout-display').innerText = `${today.workout_minutes || 0} mins`;
  } catch (e) {
    console.error('Failed to load health stats', e);
  }
}

async function quickAddWater(ml) {
  try {
    await fetch('/api/health-tracker/water', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ amount_ml: ml })
    });
    loadHealthStats();
  } catch (e) {
    console.error(e);
  }
}

async function submitHealthUpdate(e) {
  e.preventDefault();
  const water = parseInt(document.getElementById('health-input-water').value) || 0;
  const sleep = parseFloat(document.getElementById('health-input-sleep').value) || 0;
  const workout = parseInt(document.getElementById('health-input-workout').value) || 0;

  try {
    await fetch('/api/health-tracker', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ water_ml: water, sleep_hours: sleep, workout_minutes: workout })
    });
    closeModal('modal-health');
    loadHealthStats();
  } catch (err) {
    console.error(err);
  }
}

// ------------------------------------------------------------------------------
// Tasks, Reminders, Notes
// ------------------------------------------------------------------------------
async function loadTasks() {
  try {
    const res = await fetch('/api/tasks');
    const data = await res.json();
    tasksList = data.tasks || [];
    
    const countEl = document.getElementById('nav-task-count');
    if (countEl) countEl.innerText = tasksList.filter(t => t.status === 'pending').length;

    const container = document.getElementById('tasks-container');
    if (!container) return;

    if (tasksList.length === 0) {
      container.innerHTML = '<p class="text-xs text-slate-500 py-3 text-center">No tasks recorded.</p>';
      return;
    }

    container.innerHTML = tasksList.map(t => {
      const isDone = t.status === 'completed';
      return `
        <div class="flex items-center justify-between p-2.5 rounded bg-[#0d121a] border border-white/[0.04]">
          <div class="flex items-center space-x-2.5">
            <input type="checkbox" ${isDone ? 'checked' : ''} onchange="toggleTask(${t.id}, this.checked)" class="rounded bg-[#090c10] border-slate-700 text-blue-600 focus:ring-0 cursor-pointer" />
            <span class="text-xs ${isDone ? 'line-through text-slate-500' : 'text-slate-200'}">${t.title}</span>
          </div>
          <button onclick="deleteTask(${t.id})" class="text-slate-500 hover:text-rose-400 text-xs p-1">
            <i class="fa-regular fa-trash-can"></i>
          </button>
        </div>
      `;
    }).join('');
  } catch (e) {
    console.error('Failed to load tasks', e);
  }
}

async function toggleTask(id, done) {
  try {
    await fetch(`/api/tasks/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status: done ? 'completed' : 'pending' })
    });
    loadTasks();
  } catch (e) {
    console.error(e);
  }
}

async function deleteTask(id) {
  try {
    await fetch(`/api/tasks/${id}`, { method: 'DELETE' });
    loadTasks();
  } catch (e) {
    console.error(e);
  }
}

async function submitNewTask(e) {
  e.preventDefault();
  const title = document.getElementById('new-task-title').value.trim();
  const priority = document.getElementById('new-task-priority').value;

  try {
    await fetch('/api/tasks', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, priority })
    });
    closeModal('modal-new-task');
    document.getElementById('new-task-title').value = '';
    loadTasks();
  } catch (err) {
    console.error(err);
  }
}

async function loadReminders() {
  try {
    const res = await fetch('/api/reminders');
    const data = await res.json();
    remindersList = data.reminders || [];

    const container = document.getElementById('reminders-container');
    if (!container) return;

    if (remindersList.length === 0) {
      container.innerHTML = '<p class="text-xs text-slate-500 py-3 text-center">No reminders active.</p>';
      return;
    }

    container.innerHTML = remindersList.map(r => `
      <div class="flex items-center justify-between p-2.5 rounded bg-[#0d121a] border border-white/[0.04]">
        <div>
          <h5 class="text-xs font-medium text-slate-200">${r.title}</h5>
          <span class="text-[10px] text-slate-500 font-mono">${(r.remind_time || '').replace('T', ' ')}</span>
        </div>
        <button onclick="deleteReminder(${r.id})" class="text-slate-500 hover:text-rose-400 text-xs p-1">
          <i class="fa-regular fa-trash-can"></i>
        </button>
      </div>
    `).join('');
  } catch (e) {
    console.error('Failed to load reminders', e);
  }
}

async function deleteReminder(id) {
  try {
    await fetch(`/api/reminders/${id}`, { method: 'DELETE' });
    loadReminders();
  } catch (e) {
    console.error(e);
  }
}

async function submitNewReminder(e) {
  e.preventDefault();
  const title = document.getElementById('new-rem-title').value.trim();
  const remind_time = document.getElementById('new-rem-time').value;

  try {
    await fetch('/api/reminders', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, remind_time })
    });
    closeModal('modal-new-reminder');
    loadReminders();
  } catch (err) {
    console.error(err);
  }
}

async function loadNotes() {
  try {
    const res = await fetch('/api/notes');
    const data = await res.json();
    notesList = data.notes || [];

    const container = document.getElementById('notes-container');
    if (!container) return;

    if (notesList.length === 0) {
      container.innerHTML = '<p class="text-xs text-slate-500 py-3 text-center">No notes found.</p>';
      return;
    }

    container.innerHTML = notesList.map(n => `
      <div class="p-2.5 rounded bg-[#0d121a] border border-white/[0.04] space-y-1">
        <div class="flex items-center justify-between">
          <h5 class="text-xs font-semibold text-slate-200">${n.title}</h5>
          <button onclick="deleteNote(${n.id})" class="text-slate-500 hover:text-rose-400 text-xs p-0.5">
            <i class="fa-regular fa-trash-can"></i>
          </button>
        </div>
        <p class="text-[11px] text-slate-400 font-mono whitespace-pre-wrap">${n.content}</p>
      </div>
    `).join('');
  } catch (e) {
    console.error('Failed to load notes', e);
  }
}

async function deleteNote(id) {
  try {
    await fetch(`/api/notes/${id}`, { method: 'DELETE' });
    loadNotes();
  } catch (e) {
    console.error(e);
  }
}

async function submitNewNote(e) {
  e.preventDefault();
  const title = document.getElementById('new-note-title').value.trim();
  const content = document.getElementById('new-note-content').value.trim();

  try {
    await fetch('/api/notes', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, content })
    });
    closeModal('modal-new-note');
    document.getElementById('new-note-title').value = '';
    document.getElementById('new-note-content').value = '';
    loadNotes();
  } catch (err) {
    console.error(err);
  }
}

// ------------------------------------------------------------------------------
// Console & Chat Assistant
// ------------------------------------------------------------------------------
async function sendChatMessage(e) {
  e.preventDefault();
  const input = document.getElementById('chat-input');
  const msg = input.value.trim();
  if (!msg) return;

  appendChatMessage('user', msg);
  input.value = '';

  const btn = document.getElementById('chat-send-btn');
  btn.disabled = true;

  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: msg,
        agent_id: selectedAgent === 'auto' ? null : selectedAgent
      })
    });
    const data = await res.json();
    appendChatMessage('agent', data.response || 'Action completed.');
    loadAllData();
  } catch (err) {
    appendChatMessage('agent', 'Error connecting to agent: ' + err);
  } finally {
    btn.disabled = false;
  }
}

function appendChatMessage(role, text) {
  const container = document.getElementById('chat-messages');
  if (!container) return;

  const div = document.createElement('div');
  if (role === 'user') {
    div.className = 'chat-msg-user p-3 max-w-xl ml-auto text-slate-200';
    div.innerHTML = `
      <div class="flex items-center justify-between mb-1 text-[10px] text-slate-400">
        <span>You</span>
        <span>${new Date().toLocaleTimeString()}</span>
      </div>
      <p class="whitespace-pre-wrap">${text}</p>
    `;
  } else {
    div.className = 'chat-msg-agent p-3 max-w-2xl mr-auto text-slate-200';
    div.innerHTML = `
      <div class="flex items-center justify-between mb-1.5 text-[10px] text-slate-500">
        <span class="font-mono text-blue-400">Gemini Assistant</span>
        <span>${new Date().toLocaleTimeString()}</span>
      </div>
      <div class="whitespace-pre-wrap leading-relaxed">${text}</div>
    `;
  }
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
}

function clearChatFeed() {
  const container = document.getElementById('chat-messages');
  if (container) container.innerHTML = '';
}

async function requestBriefing() {
  switchTab('chat');
  appendChatMessage('user', 'Give me today\'s executive briefing.');
  try {
    const res = await fetch('/api/briefing');
    const data = await res.json();
    appendChatMessage('agent', data.briefing || data.response || 'Briefing generated.');
  } catch (e) {
    appendChatMessage('agent', 'Could not load briefing: ' + e);
  }
}

// ------------------------------------------------------------------------------
// Settings Modal & API Keys
// ------------------------------------------------------------------------------
async function openSettingsModal() {
  try {
    const res = await fetch('/api/settings');
    const data = await res.json();

    const prov = document.getElementById('settings-llm-provider');
    if (prov) prov.value = data.default_llm_provider || 'gemini';

    const tg = document.getElementById('settings-tg-username');
    if (tg) tg.value = data.telegram_bot_username || '';

    openModal('modal-settings');
  } catch (e) {
    console.error(e);
  }
}

async function saveSettings(e) {
  e.preventDefault();
  const default_llm_provider = document.getElementById('settings-llm-provider').value;
  const gemini_api_key = document.getElementById('settings-gemini-key').value.trim();
  const telegram_bot_username = document.getElementById('settings-tg-username').value.trim();

  const payload = { default_llm_provider };
  if (gemini_api_key) payload.gemini_api_key = gemini_api_key;
  if (telegram_bot_username) payload.telegram_bot_username = telegram_bot_username;

  try {
    const res = await fetch('/api/settings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    alert('Settings saved successfully!');
    closeModal('modal-settings');
    loadSystemTelemetry();
  } catch (err) {
    alert('Error saving settings: ' + err);
  }
}

// ------------------------------------------------------------------------------
// Modal Helpers
// ------------------------------------------------------------------------------
function openModal(id) {
  const m = document.getElementById(id);
  if (m) {
    m.classList.remove('hidden');
    m.classList.add('flex');
  }
}

function closeModal(id) {
  const m = document.getElementById(id);
  if (m) {
    m.classList.add('hidden');
    m.classList.remove('flex');
  }
}
