// ==============================================================================
// OMNIAGENT: Global News & Tech Intelligence View
// ==============================================================================
window.NewsView = {
  render() {
    const stage = document.getElementById("view-stage");
    if (!stage) return;
    this.currentCategory = "";
    stage.innerHTML = `
      <div class="space-y-6">
        <!-- Header & Controls -->
        <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <div class="flex items-center space-x-2 text-xs font-mono text-[#00f0ff]">
              <i class="fa-solid fa-satellite-dish"></i>
              <span>INTELLIGENCE_SUBSYSTEM // GLOBAL RADAR</span>
            </div>
            <h1 class="text-2xl font-bold tracking-tight text-[#f4f7fa] mt-1">Global Tech & Engineering Radar</h1>
            <p class="text-xs text-[#8b98a8] mt-0.5">Automated surveillance across semiconductor, cybersecurity, AI, and embedded hardware feeds.</p>
          </div>
          <div class="flex flex-col sm:flex-row items-end sm:items-center space-y-2 sm:space-y-0 sm:space-x-3">
            <div id="news-freshness-indicator" class="text-[11px] font-mono flex items-center space-x-2">
              <span class="text-[#8b98a8]">LAST UPDATED:</span>
              <span id="news-last-updated-text" class="text-[#f4f7fa] font-semibold">Checking...</span>
              <span id="news-stale-badge" class="hidden px-2 py-0.5 rounded bg-[#ffb800]/20 text-[#ffb800] border border-[#ffb800]/40 text-[9px] font-bold">STALE</span>
            </div>
            <button onclick="NewsView.syncFeeds()" id="btn-sync-news" class="px-3.5 py-1.5 rounded bg-[#00f0ff]/10 hover:bg-[#00f0ff]/20 text-[#00f0ff] border border-[#00f0ff]/30 text-xs font-mono transition flex items-center space-x-2">
              <i class="fa-solid fa-arrows-rotate"></i>
              <span>SYNC_RADAR</span>
            </button>
          </div>
        </div>

        <!-- Critical Alerts Banner (Hidden if 0) -->
        <div id="news-critical-banner" class="hidden p-4 rounded bg-[#ff3366]/10 border border-[#ff3366]/40 flex items-start space-x-3">
          <i class="fa-solid fa-triangle-exclamation text-lg text-[#ff3366] mt-0.5 animate-pulse"></i>
          <div class="flex-1">
            <div class="text-xs font-bold font-mono text-[#ff3366] uppercase">Critical Security / Infrastructure Threat Detected</div>
            <div id="news-critical-content" class="text-xs text-[#f4f7fa] mt-1 space-y-1"></div>
          </div>
        </div>

        <!-- Category Filter Tabs -->
        <div class="flex items-center space-x-2 overflow-x-auto pb-2 border-b border-[#1d2630] text-xs font-mono">
          <button onclick="NewsView.setCategory('')" class="news-cat-btn px-3 py-1.5 rounded bg-[#00f0ff]/10 text-[#00f0ff] border border-[#00f0ff]/30 font-semibold" data-cat="">ALL</button>
          <button onclick="NewsView.setCategory('electronics')" class="news-cat-btn px-3 py-1.5 rounded bg-[#11161d] text-[#8b98a8] hover:text-[#f4f7fa] border border-[#1d2630]" data-cat="electronics">ELECTRONICS & PCB</button>
          <button onclick="NewsView.setCategory('cybersecurity')" class="news-cat-btn px-3 py-1.5 rounded bg-[#11161d] text-[#8b98a8] hover:text-[#f4f7fa] border border-[#1d2630]" data-cat="cybersecurity">CYBERSECURITY</button>
          <button onclick="NewsView.setCategory('AI')" class="news-cat-btn px-3 py-1.5 rounded bg-[#11161d] text-[#8b98a8] hover:text-[#f4f7fa] border border-[#1d2630]" data-cat="AI">AI & COMPUTE</button>
          <button onclick="NewsView.setCategory('technology')" class="news-cat-btn px-3 py-1.5 rounded bg-[#11161d] text-[#8b98a8] hover:text-[#f4f7fa] border border-[#1d2630]" data-cat="technology">TECH & PLATFORMS</button>
          <button onclick="NewsView.setCategory('science')" class="news-cat-btn px-3 py-1.5 rounded bg-[#11161d] text-[#8b98a8] hover:text-[#f4f7fa] border border-[#1d2630]" data-cat="science">SCIENCE</button>
        </div>

        <!-- News Feed Grid & Digest Split -->
        <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <!-- Feed Stream (2 Cols) -->
          <div class="lg:col-span-2 space-y-3" id="news-articles-container">
            <div class="p-8 text-center text-[#8b98a8] bg-[#0d1117] border border-[#1d2630] rounded font-mono text-xs">
              <i class="fa-solid fa-circle-notch fa-spin mr-2"></i> Connecting to intelligence feeds...
            </div>
          </div>

          <!-- Executive Intelligence Digest (1 Col) -->
          <div class="space-y-4">
            <div class="bg-[#0d1117] border border-[#1d2630] rounded p-4 space-y-3">
              <div class="flex items-center justify-between pb-2 border-b border-[#1d2630]">
                <div class="text-xs font-mono font-bold text-[#f4f7fa] flex items-center space-x-2">
                  <i class="fa-solid fa-file-invoice text-[#00f0ff]"></i>
                  <span>AI EXECUTIVE DIGEST</span>
                </div>
                <span class="text-[10px] font-mono text-[#8b98a8]" id="digest-timestamp">Live</span>
              </div>
              <div id="news-digest-container" class="space-y-3 text-xs font-mono text-[#8b98a8]">
                <div class="py-4 text-center">Compiling intelligence digest...</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;
    this.refresh();
  },

  async refresh() {
    await Promise.all([
      this.loadArticles(),
      this.loadCriticalAlerts(),
      this.loadDigest()
    ]);
  },

  async loadArticles() {
    const container = document.getElementById("news-articles-container");
    if (!container) return;

    try {
      const res = await API.getNews({ category: this.currentCategory, limit: 30 });
      const items = res.news || [];

      // Update Freshness Telemetry
      const timeElem = document.getElementById("news-last-updated-text");
      const staleBadge = document.getElementById("news-stale-badge");
      if (timeElem && res.last_updated_at) {
        try {
          const d = new Date(res.last_updated_at);
          timeElem.innerText = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) + ', ' + d.toLocaleDateString();
        } catch(e) {
          timeElem.innerText = res.last_updated_at;
        }
      }
      if (staleBadge) {
        if (res.is_stale) {
          staleBadge.classList.remove("hidden");
          staleBadge.title = "Intelligence feeds have not refreshed in >6 hours. Click SYNC_RADAR to update.";
        } else {
          staleBadge.classList.add("hidden");
        }
      }

      if (!items.length) {
        container.innerHTML = `
          <div class="p-12 text-center text-[#8b98a8] bg-[#0d1117] border border-[#1d2630] rounded font-mono text-xs">
            <i class="fa-solid fa-rss text-2xl text-[#1d2630] mb-2"></i>
            <div>No articles found in this category. Click 'SYNC_RADAR' to ingest latest feeds.</div>
          </div>
        `;
        return;
      }

      container.innerHTML = items.map(item => {
        const impBadge = item.importance === 'critical'
          ? '<span class="px-1.5 py-0.5 rounded bg-[#ff3366]/20 text-[#ff3366] border border-[#ff3366]/40 text-[9px] font-bold">CRITICAL</span>'
          : item.importance === 'important'
          ? '<span class="px-1.5 py-0.5 rounded bg-[#ffb800]/20 text-[#ffb800] border border-[#ffb800]/40 text-[9px] font-bold">IMPORTANT</span>'
          : '<span class="px-1.5 py-0.5 rounded bg-[#11161d] text-[#8b98a8] border border-[#1d2630] text-[9px]">INFO</span>';

        return `
          <div class="bg-[#0d1117] hover:bg-[#11161d]/80 border border-[#1d2630] hover:border-[#00f0ff]/40 rounded p-4 transition space-y-2">
            <div class="flex items-center justify-between text-[11px] font-mono">
              <div class="flex items-center space-x-2">
                <span class="text-[#00f0ff] font-semibold">${item.source || "Feed"}</span>
                <span class="text-[#1d2630]">•</span>
                <span class="text-[#8b98a8]">${item.category}</span>
              </div>
              <div>${impBadge}</div>
            </div>
            <h3 class="text-sm font-bold text-[#f4f7fa] hover:text-[#00f0ff] transition">
              <a href="${item.url}" target="_blank" rel="noopener noreferrer">${item.title}</a>
            </h3>
            <p class="text-xs text-[#8b98a8] line-clamp-2">${item.summary}</p>
            <div class="flex items-center justify-between pt-1 text-[10px] font-mono text-[#8b98a8]">
              <span>${item.published_at || ""}</span>
              <a href="${item.url}" target="_blank" rel="noopener noreferrer" class="text-[#00f0ff] hover:underline flex items-center space-x-1">
                <span>Source</span>
                <i class="fa-solid fa-arrow-up-right-from-square text-[9px]"></i>
              </a>
            </div>
          </div>
        `;
      }).join("");
    } catch (err) {
      container.innerHTML = `<div class="p-6 text-center text-[#ff3366] bg-[#0d1117] border border-[#1d2630] rounded font-mono text-xs">Failed to load articles: ${err.message}</div>`;
    }
  },

  async loadCriticalAlerts() {
    const banner = document.getElementById("news-critical-banner");
    const content = document.getElementById("news-critical-content");
    if (!banner || !content) return;

    try {
      const res = await API.getCriticalNews();
      const alerts = res.critical_alerts || [];
      if (alerts.length > 0) {
        banner.classList.remove("hidden");
        content.innerHTML = alerts.slice(0, 3).map(a => `
          <div class="flex items-center justify-between">
            <span class="font-bold text-[#f4f7fa]">• ${a.title}</span>
            <a href="${a.url}" target="_blank" class="text-[#00f0ff] underline text-[11px] font-mono ml-2">Inspect</a>
          </div>
        `).join("");
      } else {
        banner.classList.add("hidden");
      }
    } catch (err) {
      console.warn("Could not check critical alerts:", err);
    }
  },

  async loadDigest() {
    const container = document.getElementById("news-digest-container");
    if (!container) return;

    try {
      const digest = await API.getNewsDigest({ category: this.currentCategory, limit: 10 });
      const cats = digest.digest || {};

      if (Object.keys(cats).length === 0) {
        container.innerHTML = `<div class="py-4 text-center text-[#8b98a8]">No intelligence items to summarize.</div>`;
        return;
      }

      let htmlStr = "";
      for (const [category, items] of Object.entries(cats)) {
        htmlStr += `
          <div class="space-y-1.5 pt-2">
            <div class="text-[11px] font-bold text-[#00f0ff] uppercase tracking-wider">${category}</div>
            <ul class="space-y-2">
              ${items.slice(0, 3).map(it => `
                <li class="border-l-2 border-[#1d2630] pl-2 hover:border-[#00f0ff] transition">
                  <a href="${it.url}" target="_blank" class="text-[#f4f7fa] hover:text-[#00f0ff] block font-medium leading-snug">${it.title}</a>
                  <span class="text-[10px] text-[#8b98a8]">${it.source}</span>
                </li>
              `).join("")}
            </ul>
          </div>
        `;
      }
      container.innerHTML = htmlStr;
    } catch (err) {
      container.innerHTML = `<div class="py-4 text-center text-[#ff3366]">Digest compilation error: ${err.message}</div>`;
    }
  },

  setCategory(cat) {
    this.currentCategory = cat;
    document.querySelectorAll(".news-cat-btn").forEach(btn => {
      if (btn.dataset.cat === cat) {
        btn.className = "news-cat-btn px-3 py-1.5 rounded bg-[#00f0ff]/10 text-[#00f0ff] border border-[#00f0ff]/30 font-semibold";
      } else {
        btn.className = "news-cat-btn px-3 py-1.5 rounded bg-[#11161d] text-[#8b98a8] hover:text-[#f4f7fa] border border-[#1d2630]";
      }
    });
    this.loadArticles();
    this.loadDigest();
  },

  async syncFeeds() {
    const btn = document.getElementById("btn-sync-news");
    if (!btn) return;
    try {
      btn.disabled = true;
      btn.innerHTML = `<i class="fa-solid fa-circle-notch fa-spin mr-1"></i> <span>SYNCING...</span>`;
      const res = await API.syncNews();
      alert(`Radar Synchronized!\nIngested ${res.synced_count} fresh intelligence articles.`);
      await this.refresh();
    } catch (err) {
      alert(`Feed sync error: ${err.message}`);
    } finally {
      btn.disabled = false;
      btn.innerHTML = `<i class="fa-solid fa-arrows-rotate mr-1"></i> <span>SYNC_RADAR</span>`;
    }
  }
};
