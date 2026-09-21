// State
let currentTab = 'chat';
let selectedAgent = 'auto'; // 'auto', 'personal_agent', or 'work_agent'
let tasksList = [];
let remindersList = [];
let notesList = [];
let financesList = [];
let workProjects = [];
let datasheetsList = [];
let publicInfo = {};

// Navigation
function switchTab(tabId) {
  currentTab = tabId;
  document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
  const target = document.getElementById(`tab-${tabId}`);
  if (target) target.classList.remove('hidden');

  document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
  const btn = document.getElementById(`tab-btn-${tabId}`);
  if (btn) btn.classList.add('active');

  if (tabId === 'work') loadWorkHub();
  if (tabId === 'finances') loadFinances();
  if (tabId === 'productivity') loadProductivity();
  if (tabId === 'health') loadHealthStats();
  if (tabId === 'tasks') loadTasks();
  if (tabId === 'reminders') loadReminders();
  if (tabId === 'notes') loadNotes();
  if (tabId === 'settings') loadSettings();
}

// Initial Boot
document.addEventListener('DOMContentLoaded', () => {
  loadPublicInfo();
  loadHealthEndpoint();
  loadWorkHub();
  loadFinances();
  loadProductivity();
  loadHealthStats();
  loadTasks();
  loadReminders();
  loadNotes();
  loadChatHistory();
});

function changeActiveAgent(val) {
  selectedAgent = val;
  const title = document.getElementById('chat-header-title');
  const desc = document.getElementById('chat-header-desc');
  const icon = document.getElementById('chat-header-icon');

  if (val === 'work_agent') {
    title.innerText = 'Work, PCB & Firmware Agent';
    desc.innerText = 'Specialized in embedded code, PCB layouts, datasheets & project monitoring';
    icon.className = 'w-8 h-8 rounded-lg bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 flex items-center justify-center text-xs';
    icon.innerHTML = '<i class="fa-solid fa-microchip"></i>';
  } else if (val === 'personal_agent') {
    title.innerText = 'Personal Activities Agent';
    desc.innerText = 'Specialized in daily routine, to-dos, reminders, finances & health';
    icon.className = 'w-8 h-8 rounded-lg bg-purple-500/10 text-purple-400 border border-purple-500/20 flex items-center justify-center text-xs';
    icon.innerHTML = '<i class="fa-solid fa-user-check"></i>';
  } else {
    title.innerText = 'Multi-Agent Intelligence (Auto-Routing)';
    desc.innerText = 'Intelligently routes between Personal and Work agents based on context';
    icon.className = 'w-8 h-8 rounded-lg bg-gradient-to-tr from-cyan-500/20 to-purple-500/20 text-white border border-slate-700 flex items-center justify-center text-xs';
    icon.innerHTML = '<i class="fa-solid fa-bolt"></i>';
  }
}

async function loadPublicInfo() {
  try {
    const res = await fetch('/api/public-info');
    publicInfo = await res.json();
    
    const tgBtn = document.getElementById('header-telegram-btn');
    const tgText = document.getElementById('header-telegram-text');

    if (publicInfo.telegram_link) {
      tgBtn.href = publicInfo.telegram_link;
      tgText.innerText = `@${publicInfo.telegram_username}`;
    } else {
      tgBtn.href = "#";
      tgText.innerText = "Telegram";
    }

    if (publicInfo.public_url) {
      document.getElementById('sidebar-public-indicator').innerText = publicInfo.public_url.replace('https://', '').replace('http://', '');
    }
  } catch (e) {
    console.error('Error fetching public info', e);
  }
}

function handleTelegramClick(e) {
  if (!publicInfo.telegram_link) {
    e.preventDefault();
    switchTab('settings');
    alert('Please enter your Telegram Bot Username & Token in Settings to link your bot!');
  }
}

async function loadHealthEndpoint() {
  try {
    const res = await fetch('/api/health');
    const data = await res.json();
    document.getElementById('header-status').innerText = `${data.active_agents} Agents Online`;
    document.getElementById('sidebar-user-name').innerText = data.user || 'Gowtham';
  } catch (e) {
    console.error('Health check failed', e);
  }
}

// --- WORK HUB (PCB, FIRMWARE, DATASHEETS) ---
async function loadWorkHub() {
  await Promise.all([loadWorkProjects(), loadDatasheets(), loadWorkLogs()]);
}

async function loadWorkProjects() {
  try {
    const res = await fetch('/api/work/projects');
    const data = await res.json();
    workProjects = data.projects || [];
    document.getElementById('work-projects-badge').innerText = `${workProjects.length} Proj`;

    const container = document.getElementById('work-projects-list');
    if (!workProjects || workProjects.length === 0) {
      container.innerHTML = '<p class="text-xs text-slate-500 col-span-3 py-6 text-center">No projects registered. Click "+ New Project" to create one!</p>';
      return;
    }

    container.innerHTML = '';
    workProjects.forEach(p => {
      const card = document.createElement('div');
      card.className = 'p-5 rounded-2xl bg-slate-900/80 border border-slate-800 hover:border-cyan-500/40 transition flex flex-col justify-between space-y-4';
      card.innerHTML = `
        <div>
          <div class="flex items-start justify-between">
            <div>
              <h4 class="font-bold text-sm text-white">${p.name}</h4>
              <span class="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 inline-block mt-1">${p.status}</span>
            </div>
            <button onclick="deleteWorkProject(${p.id})" class="text-slate-500 hover:text-red-400 text-xs p-1">
              <i class="fa-regular fa-trash-can"></i>
            </button>
          </div>
          <p class="text-xs text-slate-400 mt-2">${p.description || 'Hardware & Firmware project'}</p>
        </div>
        <div class="pt-3 border-t border-slate-800/80 space-y-1.5 text-xs">
          <div class="flex items-center justify-between text-slate-300">
            <span class="text-slate-500">MCU / Chip:</span>
            <code class="text-purple-300 bg-slate-800 px-1.5 py-0.5 rounded">${p.mcu_chip || 'ESP32'}</code>
          </div>
          <div class="flex items-center justify-between text-slate-300">
            <span class="text-slate-500">PCB Revision:</span>
            <code class="text-cyan-300 bg-slate-800 px-1.5 py-0.5 rounded">${p.pcb_revision || 'v1.0'}</code>
          </div>
          <div class="flex items-center justify-between text-slate-300">
            <span class="text-slate-500">Firmware Ver:</span>
            <code class="text-amber-300 bg-slate-800 px-1.5 py-0.5 rounded">${p.firmware_version || 'v1.0.0'}</code>
          </div>
        </div>
      `;
      container.appendChild(card);
    });
  } catch (e) {
    console.error('Error loading work projects', e);
  }
}

async function loadDatasheets() {
  try {
    const res = await fetch('/api/work/datasheets');
    const data = await res.json();
    datasheetsList = data.datasheets || [];

    const container = document.getElementById('datasheets-container');
    if (!datasheetsList || datasheetsList.length === 0) {
      container.innerHTML = '<p class="text-xs text-slate-500 py-6 text-center">No datasheets collected yet. Click "Fetch Datasheet" to collect one!</p>';
      return;
    }

    container.innerHTML = '';
    datasheetsList.forEach(ds => {
      const row = document.createElement('div');
      row.className = 'p-3.5 rounded-xl border border-slate-800 bg-slate-900/60 flex items-center justify-between';
      row.innerHTML = `
        <div class="flex items-center space-x-3 overflow-hidden">
          <div class="w-8 h-8 rounded-lg bg-rose-500/10 text-rose-400 flex items-center justify-center text-xs flex-shrink-0">
            <i class="fa-solid fa-file-pdf"></i>
          </div>
          <div class="truncate">
            <div class="flex items-center space-x-2">
              <span class="font-bold text-sm text-slate-200">${ds.part_number}</span>
              <span class="text-[10px] bg-slate-800 text-slate-400 px-1.5 py-0.5 rounded border border-slate-700">${ds.project_name}</span>
            </div>
            <p class="text-[11px] text-slate-500 truncate mt-0.5">${ds.description || ds.file_name} • ${ds.file_size_kb} KB</p>
          </div>
        </div>
        <div class="flex items-center space-x-2 flex-shrink-0">
          <a href="/datasheets/${ds.project_name}/${ds.file_name}" target="_blank" class="px-2.5 py-1 text-xs font-medium bg-cyan-600/20 hover:bg-cyan-600/30 text-cyan-300 rounded-lg border border-cyan-500/30 transition flex items-center space-x-1">
            <i class="fa-solid fa-eye text-[10px]"></i>
            <span>View PDF</span>
          </a>
          <button onclick="deleteDatasheet(${ds.id})" class="text-slate-500 hover:text-red-400 text-xs p-1">
            <i class="fa-regular fa-trash-can"></i>
          </button>
        </div>
      `;
      container.appendChild(row);
    });
  } catch (e) {
    console.error('Error loading datasheets', e);
  }
}

async function loadWorkLogs() {
  try {
    const res = await fetch('/api/work/logs');
    const data = await res.json();
    const logs = data.logs || [];

    const container = document.getElementById('work-logs-container');
    if (!logs || logs.length === 0) {
      container.innerHTML = '<p class="text-xs text-slate-500 py-6 text-center">No engineering milestones logged yet.</p>';
      return;
    }

    container.innerHTML = '';
    logs.forEach(l => {
      const typeColor = l.log_type === 'firmware' ? 'text-cyan-400 border-cyan-500/30 bg-cyan-500/10' :
                        l.log_type === 'pcb' ? 'text-purple-400 border-purple-500/30 bg-purple-500/10' :
                        l.log_type === 'debug' ? 'text-rose-400 border-rose-500/30 bg-rose-500/10' :
                        'text-amber-400 border-amber-500/30 bg-amber-500/10';

      const row = document.createElement('div');
      row.className = 'p-3.5 rounded-xl border border-slate-800 bg-slate-900/60 flex items-start justify-between space-x-3';
      row.innerHTML = `
        <div>
          <div class="flex items-center space-x-2">
            <span class="text-[10px] font-bold uppercase px-2 py-0.5 rounded border ${typeColor}">${l.log_type}</span>
            <span class="text-sm font-semibold text-slate-200">${l.title}</span>
          </div>
          <p class="text-xs text-slate-400 mt-1">${l.details || ''}</p>
          <p class="text-[10px] text-slate-500 mt-1">Project: <span class="text-slate-300 font-medium">${l.project_name}</span> • ${l.logged_at ? l.logged_at.split('T')[0] : ''}</p>
        </div>
      `;
      container.appendChild(row);
    });
  } catch (e) {
    console.error('Error loading work logs', e);
  }
}

// Work Modals
function openFetchDatasheetModal() {
  document.getElementById('modal-fetch-datasheet').classList.remove('hidden');
  document.getElementById('modal-fetch-datasheet').classList.add('flex');
}

async function submitFetchDatasheet(e) {
  e.preventDefault();
  const part_number = document.getElementById('fetch-part-number').value.trim();
  const project_name = document.getElementById('fetch-project-name').value.trim() || 'Fault_Analyser';
  const btn = document.getElementById('fetch-datasheet-btn');

  btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i><span>Downloading...</span>';

  try {
    const res = await fetch('/api/work/datasheets/fetch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ part_number, project_name })
    });
    const data = await res.json();
    closeModal('modal-fetch-datasheet');
    document.getElementById('fetch-part-number').value = '';
    alert(`Datasheet for ${part_number} downloaded and stored in project ${project_name}!`);
    loadDatasheets();
    loadWorkLogs();
  } catch (err) {
    alert('Error fetching datasheet.');
  } finally {
    btn.innerHTML = '<i class="fa-solid fa-cloud-arrow-down"></i><span>Fetch & Save</span>';
  }
}

function openNewProjectModal() {
  document.getElementById('modal-new-project').classList.remove('hidden');
  document.getElementById('modal-new-project').classList.add('flex');
}

async function submitNewProject(e) {
  e.preventDefault();
  const name = document.getElementById('new-proj-name').value.trim();
  const mcu_chip = document.getElementById('new-proj-mcu').value.trim() || 'ESP32';
  const pcb_revision = document.getElementById('new-proj-pcb').value.trim() || 'v1.0';
  const description = document.getElementById('new-proj-desc').value.trim();

  await fetch('/api/work/projects', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, mcu_chip, pcb_revision, description })
  });

  closeModal('modal-new-project');
  document.getElementById('new-proj-name').value = '';
  loadWorkProjects();
}

function openLogWorkModal() {
  document.getElementById('modal-log-work').classList.remove('hidden');
  document.getElementById('modal-log-work').classList.add('flex');
}

async function submitLogWork(e) {
  e.preventDefault();
  const project_name = document.getElementById('log-work-project').value.trim();
  const log_type = document.getElementById('log-work-type').value;
  const title = document.getElementById('log-work-title').value.trim();

  await fetch('/api/work/logs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ project_name, log_type, title })
  });

  closeModal('modal-log-work');
  document.getElementById('log-work-title').value = '';
  loadWorkLogs();
}

async function deleteWorkProject(id) {
  if (confirm('Delete this project?')) {
    await fetch(`/api/work/projects/${id}`, { method: 'DELETE' });
    loadWorkProjects();
  }
}

async function deleteDatasheet(id) {
  if (confirm('Delete this datasheet record?')) {
    await fetch(`/api/work/datasheets/${id}`, { method: 'DELETE' });
    loadDatasheets();
  }
}

// --- CHAT LOGIC ---
async function loadChatHistory() {
  try {
    const res = await fetch('/api/chat/history?agent_id=personal_agent');
    const data = await res.json();
    const container = document.getElementById('chat-messages');
    if (data.history && data.history.length > 0) {
      data.history.forEach(item => {
        appendMessage(item.sender, item.message, false);
      });
      container.scrollTop = container.scrollHeight;
    }
  } catch (e) {
    console.error('Error loading chat history', e);
  }
}

function appendMessage(sender, text, scroll = true, actions = [], agent_id = '') {
  const container = document.getElementById('chat-messages');
  const isUser = sender === 'user';
  
  const msgDiv = document.createElement('div');
  msgDiv.className = `flex items-start space-x-3 max-w-2xl ${isUser ? 'ml-auto flex-row-reverse space-x-reverse' : ''} animate-fade-in`;
  
  const iconDiv = document.createElement('div');
  const isWork = agent_id === 'work_agent';
  iconDiv.className = `w-8 h-8 rounded-lg flex items-center justify-center text-xs flex-shrink-0 ${isUser ? 'bg-indigo-600 text-white' : (isWork ? 'bg-cyan-600 text-white' : 'bg-purple-600 text-white')}`;
  iconDiv.innerHTML = `<i class="fa-solid ${isUser ? 'fa-user' : (isWork ? 'fa-microchip' : 'fa-robot')}"></i>`;

  const bubble = document.createElement('div');
  bubble.className = `${isUser ? 'bg-indigo-600/90 text-white rounded-tr-none' : 'bg-slate-800/90 border border-slate-700/60 text-slate-200 rounded-tl-none'} rounded-2xl p-3.5 text-sm leading-relaxed shadow-sm`;

  let formatted = text
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" class="text-cyan-400 underline font-medium hover:text-cyan-300">$1</a>')
    .replace(/`([^`]+)`/g, '<code class="bg-slate-900/80 px-1 py-0.5 rounded text-cyan-300 font-mono text-xs">$1</code>')
    .replace(/\n/g, '<br/>');

  bubble.innerHTML = formatted;

  if (actions && actions.length > 0) {
    const actionsContainer = document.createElement('div');
    actionsContainer.className = 'mt-2 pt-2 border-t border-slate-700/60 flex flex-wrap gap-1.5';
    actions.forEach(a => {
      const badge = document.createElement('span');
      badge.className = 'text-[11px] px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 flex items-center space-x-1';
      badge.innerHTML = `<i class="fa-solid fa-bolt text-[10px]"></i> <span>Action: ${a.action || 'Executed'}</span>`;
      actionsContainer.appendChild(badge);
    });
    bubble.appendChild(actionsContainer);
  }

  msgDiv.appendChild(iconDiv);
  msgDiv.appendChild(bubble);
  container.appendChild(msgDiv);

  if (scroll) {
    container.scrollTop = container.scrollHeight;
  }
}

async function handleChatSubmit(e) {
  e.preventDefault();
  const input = document.getElementById('chat-input');
  const text = input.value.trim();
  if (!text) return;

  input.value = '';
  appendMessage('user', text);

  const container = document.getElementById('chat-messages');
  const typingDiv = document.createElement('div');
  typingDiv.id = 'typing-indicator';
  typingDiv.className = 'flex items-center space-x-2 text-xs text-slate-400 py-1';
  typingDiv.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin text-cyan-400"></i><span>Agent processing...</span>';
  container.appendChild(typingDiv);
  container.scrollTop = container.scrollHeight;

  const payload = {
    message: text,
    agent_id: selectedAgent === 'auto' ? null : selectedAgent
  };

  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    typingDiv.remove();
    appendMessage('assistant', data.response || 'Done.', true, data.actions_taken, data.agent_id);
    
    // Auto-refresh modules if relevant actions taken
    if (data.actions_taken && data.actions_taken.length > 0) {
      loadWorkHub();
      loadFinances();
      loadProductivity();
      loadHealthStats();
      loadTasks();
      loadReminders();
    }
  } catch (err) {
    typingDiv.remove();
    appendMessage('assistant', 'Sorry, I encountered an error communicating with the agent.');
  }
}

function sendQuickPrompt(prompt) {
  document.getElementById('chat-input').value = prompt;
  document.getElementById('chat-submit-btn').click();
}

async function requestBriefing() {
  switchTab('chat');
  sendQuickPrompt('Give me my daily briefing');
}

function clearChatUI() {
  const container = document.getElementById('chat-messages');
  container.innerHTML = '<p class="text-center text-xs text-slate-500 py-4">Chat display cleared.</p>';
}

// --- FINANCES LOGIC ---
async function loadFinances(filterType = null) {
  try {
    const url = filterType && filterType !== 'all' ? `/api/finances?trans_type=${filterType}` : '/api/finances';
    const res = await fetch(url);
    const data = await res.json();
    financesList = data.transactions || [];
    const summary = data.summary || { total_income: 0, total_expense: 0, net_savings: 0 };

    document.getElementById('fin-total-income').innerText = `₹${summary.total_income.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`;
    document.getElementById('fin-total-expense').innerText = `₹${summary.total_expense.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`;
    document.getElementById('fin-net-savings').innerText = `₹${summary.net_savings.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`;

    renderFinances(financesList);
  } catch (e) {
    console.error('Error loading finances', e);
  }
}

function renderFinances(list) {
  const container = document.getElementById('finances-list');
  if (!list || list.length === 0) {
    container.innerHTML = '<p class="text-xs text-slate-500 py-6 text-center">No transactions recorded yet.</p>';
    return;
  }

  container.innerHTML = '';
  list.forEach(t => {
    const isInc = t.type === 'income';
    const row = document.createElement('div');
    row.className = 'p-3.5 rounded-xl border border-slate-800 bg-slate-900/60 flex items-center justify-between';
    row.innerHTML = `
      <div class="flex items-center space-x-3">
        <div class="w-8 h-8 rounded-lg ${isInc ? 'bg-emerald-500/10 text-emerald-400' : 'bg-rose-500/10 text-rose-400'} flex items-center justify-center text-xs">
          <i class="fa-solid ${isInc ? 'fa-arrow-down-left' : 'fa-arrow-up-right'}"></i>
        </div>
        <div>
          <p class="text-sm font-medium text-slate-200">${t.description || t.category}</p>
          <p class="text-[11px] text-slate-500 mt-0.5">${t.category} • ${t.date}</p>
        </div>
      </div>
      <div class="flex items-center space-x-3">
        <span class="text-sm font-bold ${isInc ? 'text-emerald-400' : 'text-rose-400'}">${isInc ? '+' : '-'}₹${t.amount.toLocaleString('en-IN', { minimumFractionDigits: 2 })}</span>
        <button onclick="deleteFinance(${t.id})" class="text-slate-500 hover:text-red-400 text-xs p-1">
          <i class="fa-regular fa-trash-can"></i>
        </button>
      </div>
    `;
    container.appendChild(row);
  });
}

function openTransactionModal(type) {
  document.getElementById('trans-type').value = type;
  document.getElementById('finance-modal-title').innerText = type === 'income' ? 'Add Income' : 'Add Expense';
  const btn = document.getElementById('finance-submit-btn');
  btn.className = type === 'income' ? 'w-full p-2 bg-emerald-600 rounded-xl text-xs font-semibold' : 'w-full p-2 bg-rose-600 rounded-xl text-xs font-semibold';
  document.getElementById('modal-finance').classList.remove('hidden');
  document.getElementById('modal-finance').classList.add('flex');
}

async function submitTransaction(e) {
  e.preventDefault();
  const type = document.getElementById('trans-type').value;
  const amount = parseFloat(document.getElementById('trans-amount').value);
  const description = document.getElementById('trans-desc').value;
  const category = document.getElementById('trans-category').value;

  await fetch('/api/finances', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ type, amount, description, category })
  });

  closeModal('modal-finance');
  document.getElementById('trans-amount').value = '';
  document.getElementById('trans-desc').value = '';
  loadFinances();
}

async function deleteFinance(id) {
  await fetch(`/api/finances/${id}`, { method: 'DELETE' });
  loadFinances();
}

// --- PRODUCTIVITY ---
async function loadProductivity() {
  try {
    const res = await fetch('/api/productivity');
    const data = await res.json();
    const summary = data.summary || { total_productive_hours: 0, total_screen_time_hours: 0, productivity_ratio_pct: 0 };

    document.getElementById('prod-total-hours').innerText = `${summary.total_productive_hours} hrs`;
    document.getElementById('prod-screen-hours').innerText = `${summary.total_screen_time_hours} hrs`;
    document.getElementById('prod-ratio-pct').innerText = `${summary.productivity_ratio_pct}%`;
    document.getElementById('prod-ratio-badge').innerText = `${summary.productivity_ratio_pct}%`;
    document.getElementById('prod-progress-bar').style.width = `${Math.min(100, summary.productivity_ratio_pct)}%`;

    renderProductivityLogs(data.logs || []);
  } catch (e) {
    console.error('Error loading productivity', e);
  }
}

function renderProductivityLogs(logs) {
  const container = document.getElementById('productivity-logs');
  if (!logs || logs.length === 0) {
    container.innerHTML = '<p class="text-xs text-slate-500 py-6 text-center">No productivity logs recorded yet.</p>';
    return;
  }

  container.innerHTML = '';
  logs.forEach(l => {
    const row = document.createElement('div');
    row.className = 'p-3.5 rounded-xl border border-slate-800 bg-slate-900/60 flex items-center justify-between';
    row.innerHTML = `
      <div>
        <p class="text-sm font-medium text-slate-200">${l.category || 'Focus Work'}</p>
        <p class="text-xs text-slate-400 mt-0.5">${l.date} ${l.notes ? `— ${l.notes}` : ''}</p>
      </div>
      <div class="flex items-center space-x-4 text-xs font-semibold">
        ${l.productive_hours > 0 ? `<span class="text-amber-400"><i class="fa-solid fa-bolt mr-1"></i>${l.productive_hours} hrs Focus</span>` : ''}
        ${l.screen_time_hours > 0 ? `<span class="text-blue-400"><i class="fa-solid fa-mobile-screen mr-1"></i>${l.screen_time_hours} hrs Phone</span>` : ''}
      </div>
    `;
    container.appendChild(row);
  });
}

function openProductivityModal() {
  document.getElementById('modal-productivity').classList.remove('hidden');
  document.getElementById('modal-productivity').classList.add('flex');
}

async function submitProductivity(e) {
  e.preventDefault();
  const productive_hours = parseFloat(document.getElementById('prod-input-hours').value || 0);
  const screen_time_hours = parseFloat(document.getElementById('prod-input-screen').value || 0);
  const category = document.getElementById('prod-input-cat').value || 'Focus Work';

  await fetch('/api/productivity', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ productive_hours, screen_time_hours, category })
  });

  closeModal('modal-productivity');
  document.getElementById('prod-input-hours').value = '';
  document.getElementById('prod-input-screen').value = '';
  loadProductivity();
}

// --- HEALTH ---
async function loadHealthStats() {
  try {
    const res = await fetch('/api/health-tracker');
    const data = await res.json();
    const today = data.today || {};

    document.getElementById('health-water-display').innerText = `${today.water_ml || 0} ml`;
    document.getElementById('water-badge').innerText = `${today.water_ml || 0}ml`;
    document.getElementById('health-sleep-display').innerText = `${today.sleep_hours || 0} hrs`;
    document.getElementById('health-workout-display').innerText = `${today.workout_minutes || 0} mins`;
    document.getElementById('health-wtype-display').innerText = today.workout_type || 'None logged';
    document.getElementById('health-mood-display').innerText = today.mood || 'Good 😊';
  } catch (e) {
    console.error('Error loading health stats', e);
  }
}

async function quickAddWater(amount) {
  try {
    await fetch('/api/health-tracker/water', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ amount_ml: amount })
    });
    loadHealthStats();
  } catch (e) {
    console.error('Error adding water', e);
  }
}

function openHealthModal() {
  document.getElementById('modal-health').classList.remove('hidden');
  document.getElementById('modal-health').classList.add('flex');
}

async function submitHealthUpdate(e) {
  e.preventDefault();
  const water_ml = parseInt(document.getElementById('health-input-water').value) || undefined;
  const sleep_hours = parseFloat(document.getElementById('health-input-sleep').value) || undefined;
  const workout_minutes = parseInt(document.getElementById('health-input-workout').value) || undefined;

  await fetch('/api/health-tracker', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ water_ml, sleep_hours, workout_minutes })
  });

  closeModal('modal-health');
  loadHealthStats();
}

// --- TASKS ---
async function loadTasks() {
  try {
    const res = await fetch('/api/tasks');
    const data = await res.json();
    tasksList = data.tasks || [];
    const pendingCount = tasksList.filter(t => t.status === 'pending').length;
    document.getElementById('tasks-badge').innerText = pendingCount;
    renderTasks(tasksList);
  } catch (e) {
    console.error('Error loading tasks', e);
  }
}

function renderTasks(list) {
  const container = document.getElementById('tasks-container');
  if (!list || list.length === 0) {
    container.innerHTML = '<p class="text-xs text-slate-500 col-span-2 py-6 text-center">No tasks found.</p>';
    return;
  }

  container.innerHTML = '';
  list.forEach(task => {
    const isDone = task.status === 'completed';
    const card = document.createElement('div');
    card.className = `p-4 rounded-xl border ${isDone ? 'bg-slate-900/40 border-slate-800/60 opacity-60' : 'bg-slate-900/80 border-slate-800'} flex items-start justify-between space-x-3`;
    card.innerHTML = `
      <div class="flex items-start space-x-3 overflow-hidden">
        <button onclick="toggleTaskStatus(${task.id}, '${isDone ? 'pending' : 'completed'}')" class="mt-0.5 text-lg ${isDone ? 'text-emerald-400' : 'text-slate-500 hover:text-purple-400'}">
          <i class="fa-${isDone ? 'solid fa-circle-check' : 'regular fa-circle'}"></i>
        </button>
        <div>
          <p class="text-sm font-medium ${isDone ? 'line-through text-slate-500' : 'text-slate-100'}">${task.title}</p>
          <span class="text-[10px] uppercase font-bold px-2 py-0.5 rounded border border-slate-700 bg-slate-800 text-slate-300 mt-1 inline-block">${task.priority}</span>
        </div>
      </div>
      <button onclick="deleteTask(${task.id})" class="text-slate-500 hover:text-red-400 text-xs p-1">
        <i class="fa-regular fa-trash-can"></i>
      </button>
    `;
    container.appendChild(card);
  });
}

async function toggleTaskStatus(id, newStatus) {
  await fetch(`/api/tasks/${id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status: newStatus }) });
  loadTasks();
}

async function deleteTask(id) {
  await fetch(`/api/tasks/${id}`, { method: 'DELETE' });
  loadTasks();
}

function openNewTaskModal() {
  document.getElementById('modal-new-task').classList.remove('hidden');
  document.getElementById('modal-new-task').classList.add('flex');
}

async function submitNewTask(e) {
  e.preventDefault();
  const title = document.getElementById('new-task-title').value;
  const priority = document.getElementById('new-task-priority').value;
  await fetch('/api/tasks', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ title, priority }) });
  closeModal('modal-new-task');
  document.getElementById('new-task-title').value = '';
  loadTasks();
}

// --- REMINDERS ---
async function loadReminders() {
  try {
    const res = await fetch('/api/reminders');
    const data = await res.json();
    remindersList = data.reminders || [];
    const activeCount = remindersList.filter(r => r.status === 'active').length;
    document.getElementById('reminders-badge').innerText = activeCount;
    renderReminders(remindersList);
  } catch (e) {
    console.error('Error loading reminders', e);
  }
}

function renderReminders(list) {
  const container = document.getElementById('reminders-container');
  if (!list || list.length === 0) {
    container.innerHTML = '<p class="text-xs text-slate-500 py-6 text-center">No reminders scheduled.</p>';
    return;
  }
  container.innerHTML = '';
  list.forEach(rem => {
    const card = document.createElement('div');
    card.className = 'p-4 rounded-xl border border-slate-800 bg-slate-900/80 flex items-center justify-between';
    card.innerHTML = `
      <div class="flex items-center space-x-3">
        <i class="fa-solid fa-bell text-orange-400"></i>
        <div>
          <p class="text-sm font-medium text-slate-200">${rem.title}</p>
          <p class="text-xs text-slate-400 mt-0.5">${rem.remind_time.replace('T', ' ')}</p>
        </div>
      </div>
      <button onclick="deleteReminder(${rem.id})" class="text-slate-500 hover:text-red-400 text-xs p-1">
        <i class="fa-regular fa-trash-can"></i>
      </button>
    `;
    container.appendChild(card);
  });
}

function openNewReminderModal() {
  document.getElementById('modal-new-reminder').classList.remove('hidden');
  document.getElementById('modal-new-reminder').classList.add('flex');
}

async function submitNewReminder(e) {
  e.preventDefault();
  const title = document.getElementById('new-rem-title').value;
  const remind_time = document.getElementById('new-rem-time').value;
  await fetch('/api/reminders', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ title, remind_time }) });
  closeModal('modal-new-reminder');
  document.getElementById('new-rem-title').value = '';
  loadReminders();
}

async function deleteReminder(id) {
  await fetch(`/api/reminders/${id}`, { method: 'DELETE' });
  loadReminders();
}

// --- NOTES ---
async function loadNotes() {
  try {
    const res = await fetch('/api/notes');
    const data = await res.json();
    notesList = data.notes || [];
    const container = document.getElementById('notes-container');
    if (!notesList || notesList.length === 0) {
      container.innerHTML = '<p class="text-xs text-slate-500 col-span-3 py-6 text-center">No notes found.</p>';
      return;
    }
    container.innerHTML = '';
    notesList.forEach(note => {
      const card = document.createElement('div');
      card.className = 'p-4 rounded-xl border border-slate-800 bg-slate-900/80 flex flex-col justify-between space-y-3';
      card.innerHTML = `
        <div>
          <div class="flex items-start justify-between">
            <h4 class="font-bold text-sm text-slate-100">${note.title}</h4>
            <button onclick="deleteNote(${note.id})" class="text-slate-500 hover:text-red-400 text-xs p-1"><i class="fa-regular fa-trash-can"></i></button>
          </div>
          <p class="text-xs text-slate-300 mt-2 whitespace-pre-wrap leading-relaxed">${note.content}</p>
        </div>
      `;
      container.appendChild(card);
    });
  } catch (e) {
    console.error('Error loading notes', e);
  }
}

function openNewNoteModal() {
  document.getElementById('modal-new-note').classList.remove('hidden');
  document.getElementById('modal-new-note').classList.add('flex');
}

async function submitNewNote(e) {
  e.preventDefault();
  const title = document.getElementById('new-note-title').value;
  const content = document.getElementById('new-note-content').value;
  await fetch('/api/notes', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ title, content }) });
  closeModal('modal-new-note');
  document.getElementById('new-note-title').value = '';
  document.getElementById('new-note-content').value = '';
  loadNotes();
}

async function deleteNote(id) {
  await fetch(`/api/notes/${id}`, { method: 'DELETE' });
  loadNotes();
}

// --- SETTINGS ---
async function loadSettings() {
  try {
    const res = await fetch('/api/settings');
    const data = await res.json();
    if (data.default_llm_provider) document.getElementById('setting-provider').value = data.default_llm_provider;
    if (data.telegram_bot_username) document.getElementById('setting-telegram-bot-username').value = data.telegram_bot_username;
  } catch (e) {
    console.error('Error loading settings', e);
  }
}

async function saveSettings(e) {
  e.preventDefault();
  const default_llm_provider = document.getElementById('setting-provider').value;
  const telegram_bot_username = document.getElementById('setting-telegram-bot-username').value.trim();
  const telegram_bot_token = document.getElementById('setting-telegram-token').value.trim();

  const body = { default_llm_provider };
  if (telegram_bot_username) body.telegram_bot_username = telegram_bot_username;
  if (telegram_bot_token) body.telegram_bot_token = telegram_bot_token;

  try {
    await fetch('/api/settings', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    alert('Settings saved successfully!');
    loadPublicInfo();
  } catch (err) {
    alert('Error saving settings.');
  }
}

function closeModal(id) {
  document.getElementById(id).classList.add('hidden');
  document.getElementById(id).classList.remove('flex');
}
