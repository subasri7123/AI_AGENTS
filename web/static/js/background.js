// ==============================================================================
// OMNIAGENT: Subtle 60fps Interactive Technical Background Canvas
// ==============================================================================
(function() {
  const canvas = document.getElementById("tech-bg-canvas");
  if (!canvas) return;

  const ctx = canvas.getContext("2d");
  let width, height;
  let mouse = { x: -1000, y: -1000 };
  let isReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function resize() {
    width = canvas.width = window.innerWidth;
    height = canvas.height = window.innerHeight;
  }
  window.addEventListener("resize", resize);
  resize();

  window.addEventListener("mousemove", (e) => {
    mouse.x = e.clientX;
    mouse.y = e.clientY;
  });

  // Nodes pool
  const NODE_COUNT = 38;
  const nodes = [];
  for (let i = 0; i < NODE_COUNT; i++) {
    nodes.push({
      x: Math.random() * width,
      y: Math.random() * height,
      vx: (Math.random() - 0.5) * 0.25,
      vy: (Math.random() - 0.5) * 0.25,
      radius: Math.random() * 1.5 + 1,
      alpha: Math.random() * 0.2 + 0.1
    });
  }

  let animationFrameId;

  function draw() {
    if (document.hidden) {
      animationFrameId = requestAnimationFrame(draw);
      return;
    }

    ctx.clearRect(0, 0, width, height);

    // 1. Fine engineering grid
    const gridSize = 48;
    ctx.strokeStyle = "rgba(29, 38, 48, 0.4)";
    ctx.lineWidth = 0.6;
    ctx.beginPath();
    for (let x = 0; x < width; x += gridSize) {
      ctx.moveTo(x, 0);
      ctx.lineTo(x, height);
    }
    for (let y = 0; y < height; y += gridSize) {
      ctx.moveTo(0, y);
      ctx.lineTo(width, y);
    }
    ctx.stroke();

    // 2. Subtle coordinate markers (+)
    ctx.fillStyle = "rgba(46, 61, 78, 0.5)";
    ctx.font = "8px JetBrains Mono, monospace";
    for (let x = gridSize * 2; x < width; x += gridSize * 4) {
      for (let y = gridSize * 2; y < height; y += gridSize * 4) {
        ctx.fillText("+", x - 2, y + 3);
      }
    }

    if (isReducedMotion) return; // Skip dynamic node drift if user requests reduced motion

    // 3. Drifting circuit nodes
    for (let i = 0; i < nodes.length; i++) {
      const n = nodes[i];
      n.x += n.vx;
      n.y += n.vy;

      if (n.x < 0) n.x = width;
      if (n.x > width) n.x = 0;
      if (n.y < 0) n.y = height;
      if (n.y > height) n.y = 0;

      // Mouse subtle interaction
      const dx = mouse.x - n.x;
      const dy = mouse.y - n.y;
      const dist = Math.sqrt(dx * dx + dy * dy);
      if (dist < 120) {
        const force = (120 - dist) / 120 * 0.4;
        n.x -= (dx / dist) * force;
        n.y -= (dy / dist) * force;
      }

      ctx.fillStyle = `rgba(0, 240, 255, ${n.alpha})`;
      ctx.beginPath();
      ctx.arc(n.x, n.y, n.radius, 0, Math.PI * 2);
      ctx.fill();

      // Connections between close nodes
      for (let j = i + 1; j < nodes.length; j++) {
        const n2 = nodes[j];
        const ndx = n.x - n2.x;
        const ndy = n.y - n2.y;
        const nDist = Math.sqrt(ndx * ndx + ndy * ndy);
        if (nDist < 140) {
          const alpha = (1 - nDist / 140) * 0.12;
          ctx.strokeStyle = `rgba(0, 112, 243, ${alpha})`;
          ctx.lineWidth = 0.5;
          ctx.beginPath();
          ctx.moveTo(n.x, n.y);
          ctx.lineTo(n2.x, n2.y);
          ctx.stroke();
        }
      }
    }

    animationFrameId = requestAnimationFrame(draw);
  }

  draw();
})();
