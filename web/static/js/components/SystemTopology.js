// ==============================================================================
// OMNIAGENT: Interactive Central System Topology Visualizer
// ==============================================================================
class SystemTopology {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    if (!this.container) return;
    this.init();
  }

  init() {
    this.container.innerHTML = `
      <div class="relative w-full h-[280px] bg-[#0d1117] border border-[#1d2630] rounded-lg overflow-hidden flex items-center justify-center p-4">
        <!-- Grid overlay -->
        <div class="absolute inset-0 bg-[radial-gradient(#1d2630_1px,transparent_1px)] [background-size:16px_16px] opacity-40"></div>

        <!-- SVG Network -->
        <svg id="topology-svg" class="w-full h-full relative z-10" viewBox="0 0 680 260">
          <defs>
            <linearGradient id="cyanGrad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="#00f0ff" stop-opacity="0.8"/>
              <stop offset="100%" stop-color="#0070f3" stop-opacity="0.2"/>
            </linearGradient>
            <linearGradient id="emeraldGrad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="#00e599" stop-opacity="0.8"/>
              <stop offset="100%" stop-color="#0070f3" stop-opacity="0.2"/>
            </linearGradient>
            <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
              <feGaussianBlur stdDeviation="3" result="blur" />
              <feComposite in="SourceGraphic" in2="blur" operator="over" />
            </filter>
          </defs>

          <!-- Links -->
          <g id="topology-links" stroke="#1d2630" stroke-width="1.2">
            <!-- Core to Tier 1 -->
            <line x1="340" y1="45" x2="150" y2="120" stroke="url(#cyanGrad)" stroke-width="1.5" class="topo-link" />
            <line x1="340" y1="45" x2="340" y2="120" stroke="url(#cyanGrad)" stroke-width="1.5" class="topo-link" />
            <line x1="340" y1="45" x2="530" y2="120" stroke="url(#cyanGrad)" stroke-width="1.5" class="topo-link" />

            <!-- Tier 1 to Leaf nodes -->
            <line x1="150" y1="120" x2="90" y2="205" stroke="#1d2630" stroke-dasharray="2 2" />
            <line x1="150" y1="120" x2="200" y2="205" stroke="#1d2630" stroke-dasharray="2 2" />

            <line x1="340" y1="120" x2="290" y2="205" stroke="#1d2630" stroke-dasharray="2 2" />
            <line x1="340" y1="120" x2="390" y2="205" stroke="#1d2630" stroke-dasharray="2 2" />

            <line x1="530" y1="120" x2="480" y2="205" stroke="#1d2630" stroke-dasharray="2 2" />
            <line x1="530" y1="120" x2="580" y2="205" stroke="#1d2630" stroke-dasharray="2 2" />
          </g>

          <!-- Animated Data Packets -->
          <circle r="2.5" fill="#00f0ff" filter="url(#glow)">
            <animateMotion path="M 340 45 L 150 120" dur="2.4s" repeatCount="indefinite" />
          </circle>
          <circle r="2.5" fill="#00e599" filter="url(#glow)">
            <animateMotion path="M 340 45 L 340 120" dur="1.8s" repeatCount="indefinite" />
          </circle>
          <circle r="2.5" fill="#00f0ff" filter="url(#glow)">
            <animateMotion path="M 340 45 L 530 120" dur="2.8s" repeatCount="indefinite" />
          </circle>

          <!-- Nodes -->
          <!-- CORE -->
          <g class="cursor-pointer topo-node" data-id="core">
            <circle cx="340" cy="45" r="14" fill="#07090c" stroke="#00f0ff" stroke-width="2" filter="url(#glow)"/>
            <circle cx="340" cy="45" r="5" fill="#00f0ff">
              <animate attributeName="r" values="4;6;4" dur="2s" repeatCount="indefinite" />
            </circle>
            <text x="340" y="24" text-anchor="middle" fill="#f4f7fa" font-size="11" font-weight="600" font-family="JetBrains Mono, monospace">OMNIAGENT CORE</text>
            <text x="340" y="68" text-anchor="middle" fill="#00e599" font-size="8" font-family="JetBrains Mono, monospace">24/7 ONLINE</text>
          </g>

          <!-- WORK AGENT -->
          <g class="cursor-pointer topo-node" data-id="work">
            <circle cx="150" cy="120" r="11" fill="#0d1117" stroke="#0070f3" stroke-width="1.8" />
            <circle cx="150" cy="120" r="4" fill="#0070f3" />
            <text x="150" y="142" text-anchor="middle" fill="#f4f7fa" font-size="10" font-weight="500" font-family="JetBrains Mono, monospace">WORK AGENT</text>
          </g>

          <!-- ENGINEERING AGENT -->
          <g class="cursor-pointer topo-node" data-id="engineering">
            <circle cx="340" cy="120" r="12" fill="#0d1117" stroke="#00e599" stroke-width="1.8" filter="url(#glow)"/>
            <circle cx="340" cy="120" r="4" fill="#00e599" />
            <text x="340" y="142" text-anchor="middle" fill="#f4f7fa" font-size="10" font-weight="500" font-family="JetBrains Mono, monospace">ENGINEERING</text>
          </g>

          <!-- PERSONAL AGENT -->
          <g class="cursor-pointer topo-node" data-id="personal">
            <circle cx="530" cy="120" r="11" fill="#0d1117" stroke="#0070f3" stroke-width="1.8" />
            <circle cx="530" cy="120" r="4" fill="#0070f3" />
            <text x="530" y="142" text-anchor="middle" fill="#f4f7fa" font-size="10" font-weight="500" font-family="JetBrains Mono, monospace">PERSONAL</text>
          </g>

          <!-- Leaves: Work -->
          <g class="topo-leaf" data-id="tasks">
            <circle cx="90" cy="205" r="5" fill="#11161d" stroke="#1d2630" />
            <text x="90" y="222" text-anchor="middle" fill="#8b98a8" font-size="9" font-family="JetBrains Mono, monospace">TASKS</text>
          </g>
          <g class="topo-leaf" data-id="jobs">
            <circle cx="200" cy="205" r="5" fill="#11161d" stroke="#1d2630" />
            <text x="200" y="222" text-anchor="middle" fill="#8b98a8" font-size="9" font-family="JetBrains Mono, monospace">JOBS</text>
          </g>

          <!-- Leaves: Engineering -->
          <g class="topo-leaf" data-id="pcb">
            <circle cx="290" cy="205" r="5" fill="#11161d" stroke="#00e599" stroke-width="1.2" />
            <text x="290" y="222" text-anchor="middle" fill="#00e599" font-size="9" font-family="JetBrains Mono, monospace">PCB & MCU</text>
          </g>
          <g class="topo-leaf" data-id="datasheets">
            <circle cx="390" cy="205" r="5" fill="#11161d" stroke="#00e599" stroke-width="1.2" />
            <text x="390" y="222" text-anchor="middle" fill="#00e599" font-size="9" font-family="JetBrains Mono, monospace">DATASHEETS</text>
          </g>

          <!-- Leaves: Personal -->
          <g class="topo-leaf" data-id="finance">
            <circle cx="480" cy="205" r="5" fill="#11161d" stroke="#1d2630" />
            <text x="480" y="222" text-anchor="middle" fill="#8b98a8" font-size="9" font-family="JetBrains Mono, monospace">FINANCES</text>
          </g>
          <g class="topo-leaf" data-id="health">
            <circle cx="580" cy="205" r="5" fill="#11161d" stroke="#1d2630" />
            <text x="580" y="222" text-anchor="middle" fill="#8b98a8" font-size="9" font-family="JetBrains Mono, monospace">HEALTH</text>
          </g>
        </svg>

        <!-- Dynamic Tooltip -->
        <div id="topo-tooltip" class="absolute bottom-3 left-4 text-xs font-mono bg-[#11161d]/90 border border-[#1d2630] px-3 py-1.5 rounded shadow-lg opacity-0 pointer-events-none transition-opacity duration-150 text-[#8b98a8]">
          Hover nodes to inspect live system architecture
        </div>
      </div>
    `;

    this.bindEvents();
  }

  bindEvents() {
    const tooltip = document.getElementById("topo-tooltip");
    const nodeData = {
      core: "OMNIAGENT CORE: Central Event Bus & ReAct Orchestrator [41 tests verified]",
      work: "WORK AGENT: Project workspace management, Git repository & FreeRTOS milestones",
      engineering: "ENGINEERING AGENT: KiCad PCB layouts, MCU registers, SHA-256 Datasheet Vault",
      personal: "PERSONAL AGENT: Habit tracking, daily executive briefings, financial ledger",
      tasks: "TASKS: Priority-queued deliverables with deadline synchronization",
      jobs: "QUEUE: Durable background queue with exponential backoff & worker loop",
      pcb: "PCB & MCU: ESP32, STM32, PIC architecture tracking & memory pinouts",
      datasheets: "DATASHEET VAULT: Magic byte verified (%PDF-), SHA-256 checksummed PDFs",
      finance: "FINANCE: Cashflow tracking, runway estimation, income & expenses",
      health: "HEALTH: Water hydration logging, sleep tracking, and focus intervals"
    };

    this.container.querySelectorAll(".topo-node, .topo-leaf").forEach(el => {
      el.addEventListener("mouseenter", () => {
        const id = el.getAttribute("data-id");
        if (tooltip && nodeData[id]) {
          tooltip.textContent = nodeData[id];
          tooltip.style.opacity = "1";
        }
      });
      el.addEventListener("mouseleave", () => {
        if (tooltip) tooltip.style.opacity = "0";
      });
    });
  }
}

window.SystemTopology = SystemTopology;
