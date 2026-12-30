// ===== کپی شماره کارت =====
document.addEventListener("click", (e) => {
  const el = e.target.closest("[data-copy]");
  if (!el) return;
  const text = el.getAttribute("data-copy");
  if (!text) return;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(() => {
      el.classList.add("copied");
      const hint = el.querySelector(".copy-hint");
      const old = hint ? hint.textContent : "";
      if (hint) hint.textContent = "✓ کپی شد";
      setTimeout(() => {
        el.classList.remove("copied");
        if (hint) hint.textContent = old;
      }, 1800);
    }).catch(() => {});
  }
});

// ===== تب‌های پنل مدیریت =====
document.addEventListener("click", (e) => {
  const tab = e.target.closest(".admin-tab");
  if (!tab || !tab.dataset.tab) return;
  document.querySelectorAll(".admin-tab").forEach(t => t.classList.remove("active"));
  document.querySelectorAll(".admin-panel").forEach(p => p.classList.remove("active"));
  tab.classList.add("active");
  const panel = document.getElementById("tab-" + tab.dataset.tab);
  if (panel) panel.classList.add("active");
});

// ===== جست‌وجوی زنده کوپن‌ها =====
document.addEventListener("input", (e) => {
  if (e.target.id !== "couponSearch") return;
  const q = e.target.value.trim().toLowerCase();
  document.querySelectorAll("#couponsBody tr").forEach(tr => {
    const hay = (tr.dataset.search || "").toLowerCase();
    tr.style.display = (!q || hay.includes(q)) ? "" : "none";
  });
});

// ===== جلوگیری از ارسال دوباره فرم‌ها =====
document.querySelectorAll("form").forEach(f => {
  f.addEventListener("submit", () => {
    const btn = f.querySelector('button[type="submit"]');
    if (btn) {
      setTimeout(() => { btn.disabled = true; }, 20);
      setTimeout(() => { btn.disabled = false; }, 3000);
    }
  });
});

// ===== FAQ: فقط یک آکاردئون هم‌زمان باز باشد =====
document.querySelectorAll(".faq-item").forEach(item => {
  item.addEventListener("toggle", () => {
    if (item.open) {
      document.querySelectorAll(".faq-item").forEach(other => {
        if (other !== item) other.open = false;
      });
    }
  });
});

// ============================================================
// 1) پس‌زمینهٔ مایع قهوه‌ای (Liquid Coffee)
// ============================================================
(function () {
  if (document.getElementById("coffeeBg")) return;

  const canvas = document.createElement("canvas");
  canvas.id = "coffeeBg";
  document.body.prepend(canvas);

  const ctx = canvas.getContext("2d");
  let W = 0, H = 0, t = 0;
  const mouse = { x: 0.5, y: 0.5, tx: 0.5, ty: 0.5 };
  let scrollP = 0;
  let ripples = [];

  function resize() {
    const dpr = window.devicePixelRatio || 1;
    W = canvas.width = Math.floor(window.innerWidth * dpr);
    H = canvas.height = Math.floor(window.innerHeight * dpr);
    canvas.style.width = window.innerWidth + "px";
    canvas.style.height = window.innerHeight + "px";
  }

  function drawWave(yBase, amp, freq, speed, color, alpha) {
    ctx.beginPath();
    ctx.moveTo(0, H);
    for (let x = 0; x <= W; x += 6) {
      const nx = x / W;
      const wave =
        Math.sin(nx * freq + t * speed) * amp +
        Math.sin(nx * freq * 2 + t * speed * 0.7 + mouse.x * 6) * (amp * 0.4) +
        Math.cos(nx * freq * 0.5 + t * speed * 1.3 + mouse.y * 6) * (amp * 0.3);
      ctx.lineTo(x, yBase + wave);
    }
    ctx.lineTo(W, H);
    ctx.closePath();
    ctx.globalAlpha = alpha;
    ctx.fillStyle = color;
    ctx.fill();
    ctx.globalAlpha = 1;
  }

  function drawRipples() {
    for (let i = ripples.length - 1; i >= 0; i--) {
      const r = ripples[i];
      r.age += 0.02;
      r.rad += 2.5;
      const a = Math.max(0, 0.35 - r.age * 0.35);
      if (a <= 0) { ripples.splice(i, 1); continue; }
      ctx.beginPath();
      ctx.arc(r.x, r.y, r.rad, 0, Math.PI * 2);
      ctx.strokeStyle = "rgba(123, 74, 34, " + a.toFixed(3) + ")";
      ctx.lineWidth = 3;
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(r.x, r.y, r.rad * 0.55, 0, Math.PI * 2);
      ctx.strokeStyle = "rgba(201, 146, 47, " + (a * 0.8).toFixed(3) + ")";
      ctx.lineWidth = 2;
      ctx.stroke();
    }
  }

  function frame() {
    mouse.x += (mouse.tx - mouse.x) * 0.05;
    mouse.y += (mouse.ty - mouse.y) * 0.05;
    t += 0.012;

    const g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0,    "#fbf6ec");
    g.addColorStop(0.45, "#f2e3c9");
    g.addColorStop(1,    "#d9b382");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, W, H);

    const shift = scrollP * H * 0.25;
    const my = (mouse.y - 0.5) * 80;

    drawWave(H * 0.35 + shift + my * 0.2, 28, 3.2, 1.0, "#caa06a", 0.30);
    drawWave(H * 0.50 + shift + my * 0.3, 36, 2.4, 0.8, "#b98a56", 0.32);
    drawWave(H * 0.65 + shift + my * 0.4, 44, 2.0, 0.6, "#a06e3d", 0.30);
    drawWave(H * 0.80 + shift + my * 0.5, 52, 1.6, 0.5, "#7b4a22", 0.32);

    const rg = ctx.createRadialGradient(
      W * (0.5 + (mouse.x - 0.5) * 0.4),
      H * (0.3 + (mouse.y - 0.5) * 0.3),
      0,
      W * 0.5, H * 0.4, W * 0.7
    );
    rg.addColorStop(0, "rgba(255, 220, 160, 0.35)");
    rg.addColorStop(1, "rgba(255, 220, 160, 0)");
    ctx.fillStyle = rg;
    ctx.fillRect(0, 0, W, H);

    drawRipples();
    requestAnimationFrame(frame);
  }

  window.addEventListener("resize", resize);
  window.addEventListener("mousemove", (e) => {
    mouse.tx = e.clientX / window.innerWidth;
    mouse.ty = e.clientY / window.innerHeight;
  });
  window.addEventListener("mousedown", (e) => {
    const dpr = window.devicePixelRatio || 1;
    ripples.push({ x: e.clientX * dpr, y: e.clientY * dpr, rad: 4, age: 0 });
  });
  window.addEventListener("touchstart", (e) => {
    if (!e.touches[0]) return;
    const dpr = window.devicePixelRatio || 1;
    mouse.tx = e.touches[0].clientX / window.innerWidth;
    mouse.ty = e.touches[0].clientY / window.innerHeight;
    ripples.push({ x: e.touches[0].clientX * dpr, y: e.touches[0].clientY * dpr, rad: 4, age: 0 });
  }, { passive: true });
  window.addEventListener("scroll", () => {
    const docH = document.documentElement.scrollHeight - window.innerHeight;
    scrollP = docH > 0 ? window.scrollY / docH : 0;
  }, { passive: true });

  resize();
  frame();
})();

// ============================================================
// 2) فنجون شناور + نوار پیشرفت (Scroll FX)
// ============================================================
(function () {
  if (document.getElementById("scrollFx")) return;
  const wrap = document.createElement("div");
  wrap.id = "scrollFx";
  document.body.appendChild(wrap);

  const bar = document.createElement("div");
  bar.className = "scroll-progress";
  wrap.appendChild(bar);

  const cup = document.createElement("div");
  cup.className = "scroll-cup";
  cup.innerHTML = `
    <svg viewBox="0 0 64 64" aria-hidden="true">
      <path class="cup-body" d="M14 24h32v12a14 14 0 0 1-14 14h-4a14 14 0 0 1-14-14Z"/>
      <path class="cup-handle" d="M46 28h4a6 6 0 0 1 0 12h-4"/>
      <path class="cup-liquid" d="M17 30h26v6a11 11 0 0 1-11 11h-4a11 11 0 0 1-11-11Z"/>
      <path class="cup-steam" d="M26 18c-3-4 3-7 0-11"/>
      <path class="cup-steam" d="M33 18c-3-4 3-7 0-11"/>
      <path class="cup-steam" d="M40 18c-3-4 3-7 0-11"/>
    </svg>
  `;
  wrap.appendChild(cup);

  function update() {
    const scrollTop = window.pageYOffset || document.documentElement.scrollTop;
    const docHeight = document.documentElement.scrollHeight - window.innerHeight;
    const pct = docHeight > 0 ? (scrollTop / docHeight) : 0;

    bar.style.width = (pct * 100).toFixed(2) + "%";

    const maxY = window.innerHeight - 130;
    const y = maxY - pct * maxY;
    const rot = (pct * 40) - 20;
    cup.style.transform = `translateY(${y}px) rotate(${rot}deg)`;
    cup.style.opacity = (0.55 + pct * 0.45).toFixed(2);
  }

  window.addEventListener("scroll", update, { passive: true });
  window.addEventListener("resize", update);
  update();
})();