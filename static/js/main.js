/* ================================================================
   ExpenseIQ — main.js
   ================================================================ */

// ----------------------------------------------------------------
// SIDEBAR TOGGLE
// ----------------------------------------------------------------
const sidebar      = document.getElementById('sidebar');
const hamburgerBtn = document.getElementById('hamburgerBtn');
const sidebarClose = document.getElementById('sidebarClose');
const overlay      = document.getElementById('drawerOverlay');

function openSidebar() {
  sidebar?.classList.add('open');
  overlay?.classList.add('show');
  document.body.style.overflow = 'hidden';
}
function closeSidebar() {
  sidebar?.classList.remove('open');
  overlay?.classList.remove('show');
  document.body.style.overflow = '';
}

hamburgerBtn?.addEventListener('click', openSidebar);
sidebarClose?.addEventListener('click', closeSidebar);
overlay?.addEventListener('click', closeSidebar);
window.addEventListener('resize', () => { if (window.innerWidth > 768) closeSidebar(); });

// ----------------------------------------------------------------
// AUTO-DISMISS TOASTS
// ----------------------------------------------------------------
setTimeout(() => {
  document.querySelectorAll('.toast').forEach(t => {
    t.style.transition = 'opacity .4s';
    t.style.opacity = '0';
    setTimeout(() => t.remove(), 400);
  });
}, 4500);

// ----------------------------------------------------------------
// ANIMATED NUMBER COUNTERS
// ----------------------------------------------------------------
function animateNumber(el, to, prefix = '', suffix = '', decimals = 0, duration = 900) {
  const start = performance.now();
  function tick(now) {
    const p = Math.min((now - start) / duration, 1);
    const ease = 1 - Math.pow(1 - p, 3);
    const val = (to * ease).toFixed(decimals);
    el.textContent = prefix + val + suffix;
    if (p < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

function initCounters() {
  document.querySelectorAll('[data-count]').forEach(el => {
    const to       = parseFloat(el.dataset.count   || '0');
    const prefix   = el.dataset.prefix  || '';
    const suffix   = el.dataset.suffix  || '';
    const decimals = parseInt(el.dataset.decimals || '0');
    // Delay slightly so page is visible first
    setTimeout(() => animateNumber(el, to, prefix, suffix, decimals), 200);
  });
}

// ----------------------------------------------------------------
// CHART.JS GLOBAL DEFAULTS
// ----------------------------------------------------------------
if (typeof Chart !== 'undefined') {
  Chart.defaults.color               = '#8b9cb6';
  Chart.defaults.borderColor         = 'rgba(255,255,255,0.05)';
  Chart.defaults.font.family         = "'Inter', sans-serif";
  Chart.defaults.font.size           = 12;
  Chart.defaults.plugins.tooltip.padding         = 10;
  Chart.defaults.plugins.tooltip.backgroundColor = 'rgba(15,23,42,0.95)';
  Chart.defaults.plugins.tooltip.titleColor       = '#f0f4ff';
  Chart.defaults.plugins.tooltip.bodyColor        = '#8b9cb6';
  Chart.defaults.plugins.tooltip.borderColor      = 'rgba(99,102,241,0.3)';
  Chart.defaults.plugins.tooltip.borderWidth      = 1;
  Chart.defaults.plugins.tooltip.cornerRadius     = 10;
  Chart.defaults.plugins.legend.position          = 'bottom';
  Chart.defaults.plugins.legend.labels.padding    = 16;
  Chart.defaults.plugins.legend.labels.usePointStyle = true;
  Chart.defaults.plugins.legend.labels.pointStyleWidth   = 10;
}

// ----------------------------------------------------------------
// CHART HELPERS
// ----------------------------------------------------------------
const charts = {};

async function fetchJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

function destroyChart(id) {
  if (charts[id]) { charts[id].destroy(); delete charts[id]; }
}

// Gradient helper
function vertGradient(ctx, top, bottom) {
  const g = ctx.createLinearGradient(0, 0, 0, ctx.canvas.offsetHeight || 300);
  g.addColorStop(0, top);
  g.addColorStop(1, bottom);
  return g;
}

// ----------------------------------------------------------------
// DASHBOARD CHARTS
// ----------------------------------------------------------------
async function initDashboard(month, year) {
  // Category Doughnut
  try {
    const d = await fetchJSON(`/api/category-breakdown?month=${month}&year=${year}`);
    destroyChart('catChart');
    if (d.data.length === 0) {
      const el = document.getElementById('catChart');
      if (el) el.closest('.chart-wrap').insertAdjacentHTML('beforeend',
        '<p class="text-center text-muted fs-13" style="margin-top:80px">No data yet</p>');
    } else {
      const ctx = document.getElementById('catChart')?.getContext('2d');
      if (ctx) charts['catChart'] = new Chart(ctx, {
        type: 'doughnut',
        data: {
          labels: d.labels,
          datasets: [{ data: d.data, backgroundColor: d.colors, borderWidth: 2,
            borderColor: 'rgba(8,13,26,0.8)', hoverOffset: 6 }]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          cutout: '68%',
          plugins: {
            legend: { position: 'right', labels: { font: { size: 11 }, boxWidth: 10, padding: 12 } },
            tooltip: { callbacks: { label: ctx => ` ₹${ctx.raw.toFixed(2)}` } }
          }
        }
      });
    }
  } catch(e) { console.warn('catChart', e); }

  // 7-Day Bar
  try {
    const d = await fetchJSON(`/api/daily-spending?month=${month}&year=${year}`);
    destroyChart('dailyChart');
    const ctx = document.getElementById('dailyChart')?.getContext('2d');
    if (ctx) {
      const grad = vertGradient(ctx, 'rgba(99,102,241,0.7)', 'rgba(99,102,241,0.05)');
      charts['dailyChart'] = new Chart(ctx, {
        type: 'bar',
        data: {
          labels: d.labels,
          datasets: [{
            label: 'Daily Spend (₹)', data: d.data,
            backgroundColor: grad, borderRadius: 4,
            borderSkipped: false, borderWidth: 0,
          }]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          plugins: { legend: { display: false },
            tooltip: { callbacks: { label: ctx => ` ₹${ctx.raw.toFixed(2)}` } } },
          scales: {
            x: { grid: { display: false }, ticks: { maxTicksLimit: 10 } },
            y: { grid: { color: 'rgba(255,255,255,0.04)' },
                 ticks: { callback: v => `₹${v}` } }
          }
        }
      });
    }
  } catch(e) { console.warn('dailyChart', e); }
}

// ----------------------------------------------------------------
// ANALYTICS CHARTS
// ----------------------------------------------------------------
async function initAnalytics(year, month) {
  // Monthly Bar
  try {
    const d = await fetchJSON(`/api/monthly-trend?year=${year}`);
    destroyChart('monthlyChart');
    const ctx = document.getElementById('monthlyChart')?.getContext('2d');
    if (ctx) {
      const grad = vertGradient(ctx, 'rgba(99,102,241,.75)', 'rgba(99,102,241,.05)');
      charts['monthlyChart'] = new Chart(ctx, {
        type: 'bar',
        data: {
          labels: d.labels,
          datasets: [{
            label: 'Monthly Spending (₹)', data: d.data,
            backgroundColor: d.data.map((_,i) => i === month - 1
              ? 'rgba(251,191,36,0.8)' : 'rgba(99,102,241,0.65)'),
            borderRadius: 6, borderSkipped: false,
          }]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          plugins: { legend: { display: false },
            tooltip: { callbacks: { label: ctx => ` ₹${ctx.raw.toFixed(2)}` } } },
          scales: {
            x: { grid: { display: false } },
            y: { grid: { color: 'rgba(255,255,255,.04)' },
                 ticks: { callback: v => `₹${v}` } }
          }
        }
      });
    }
  } catch(e) { console.warn('monthlyChart', e); }

  // Weekly Line
  try {
    let weeklyOffset = 0;
    let weeklyWeeks = 8;
    const nextBtn = document.getElementById('weeklyNext');
    const prevBtn = document.getElementById('weeklyPrev');

    async function loadWeeklyChart(weeks, offset) {
      const d = await fetchJSON(`/api/weekly-trend?weeks=${weeks}&offset=${offset}`);
      destroyChart('weeklyChart');
      const ctx = document.getElementById('weeklyChart')?.getContext('2d');
      if (ctx) {
        const grad = vertGradient(ctx, 'rgba(34,211,238,.35)', 'rgba(34,211,238,.02)');
        charts['weeklyChart'] = new Chart(ctx, {
          type: 'line',
          data: {
            labels: d.labels,
            datasets: [{
              label: 'Weekly Total (₹)', data: d.data,
              borderColor: '#22d3ee', borderWidth: 2.5,
              backgroundColor: grad, fill: true,
              tension: 0.4, pointRadius: 4, pointBackgroundColor: '#22d3ee',
              pointHoverRadius: 6,
            }]
          },
          options: {
            responsive: true, maintainAspectRatio: false,
            plugins: { legend: { display: false },
              tooltip: { callbacks: { label: ctx => ` ₹${ctx.raw.toFixed(2)}` } } },
            scales: {
              x: { grid: { display: false } },
              y: { grid: { color: 'rgba(255,255,255,.04)' },
                   ticks: { callback: v => `₹${v}` } }
            }
          }
        });
      }
      // disable forward button when at present (offset=0)
      if (nextBtn) nextBtn.disabled = (offset === 0);
    }

    loadWeeklyChart(weeklyWeeks, weeklyOffset);

    document.querySelectorAll('#weeklyTimeline .tl-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('#weeklyTimeline .tl-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        weeklyWeeks = parseInt(btn.dataset.weeks);
        weeklyOffset = 0;
        loadWeeklyChart(weeklyWeeks, weeklyOffset);
      });
    });

    if (prevBtn) prevBtn.addEventListener('click', () => {
      weeklyOffset += weeklyWeeks;
      loadWeeklyChart(weeklyWeeks, weeklyOffset);
    });
    if (nextBtn) nextBtn.addEventListener('click', () => {
      weeklyOffset = Math.max(0, weeklyOffset - weeklyWeeks);
      loadWeeklyChart(weeklyWeeks, weeklyOffset);
    });
  } catch(e) { console.warn('weeklyChart', e); }

  // Category Doughnut
  try {
    const d = await fetchJSON(`/api/category-breakdown?month=${month}&year=${year}`);
    destroyChart('catBreakdown');
    const ctx = document.getElementById('catBreakdown')?.getContext('2d');
    if (ctx && d.data.length > 0) charts['catBreakdown'] = new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: d.labels,
        datasets: [{ data: d.data, backgroundColor: d.colors, borderWidth: 2,
          borderColor: 'rgba(8,13,26,0.8)', hoverOffset: 6 }]
      },
      options: {
        responsive: true, maintainAspectRatio: false, cutout: '65%',
        plugins: {
          legend: { position: 'right', labels: { font: { size: 11 }, padding: 12 } },
          tooltip: { callbacks: { label: ctx => ` ₹${ctx.raw.toFixed(2)}` } }
        }
      }
    });
  } catch(e) { console.warn('catBreakdown', e); }

  // Budget vs Actual
  try {
    async function loadBvaChart(m, y) {
      const d = await fetchJSON(`/api/budget-vs-actual?month=${m}&year=${y}`);
      destroyChart('bvaChart');
      const ctx = document.getElementById('bvaChart')?.getContext('2d');
      if (!ctx) return;
      if (d.labels.length === 0) {
        // show empty state
        destroyChart('bvaChart');
        return;
      }
      charts['bvaChart'] = new Chart(ctx, {
        type: 'bar',
        data: {
          labels: d.labels,
          datasets: [
            { label: 'Budget',  data: d.budgets, backgroundColor: 'rgba(129,140,248,0.5)',
              borderColor: 'rgba(129,140,248,0.8)', borderWidth: 1.5, borderRadius: 5 },
            { label: 'Actual',  data: d.actuals,
              backgroundColor: d.actuals.map((a,i) =>
                a > d.budgets[i] ? 'rgba(251,113,133,0.6)' : 'rgba(52,211,153,0.6)'),
              borderColor: d.actuals.map((a,i) =>
                a > d.budgets[i] ? 'rgba(251,113,133,0.9)' : 'rgba(52,211,153,0.9)'),
              borderWidth: 1.5, borderRadius: 5 },
          ]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          plugins: { tooltip: { callbacks: { label: ctx => ` ₹${ctx.raw.toFixed(2)}` } } },
          scales: {
            x: { grid: { display: false } },
            y: { grid: { color: 'rgba(255,255,255,.04)' },
                 ticks: { callback: v => `₹${v}` } }
          }
        }
      });
    }
    loadBvaChart(month, year);
    const bvaMonthEl = document.getElementById('bvaMonth');
    const bvaYearEl  = document.getElementById('bvaYear');
    if (bvaMonthEl) bvaMonthEl.addEventListener('change', () =>
      loadBvaChart(parseInt(bvaMonthEl.value), parseInt(bvaYearEl.value)));
    if (bvaYearEl)  bvaYearEl.addEventListener('change',  () =>
      loadBvaChart(parseInt(bvaMonthEl.value), parseInt(bvaYearEl.value)));
  } catch(e) { console.warn('bvaChart', e); }
}

// ----------------------------------------------------------------
// DELETE CONFIRMATION MODAL
// ----------------------------------------------------------------
function confirmDelete(formId, name) {
  const modal = document.getElementById('deleteModal');
  const titleEl = document.getElementById('deleteItemName');
  const confirmBtn = document.getElementById('deleteConfirmBtn');
  if (!modal) return;

  if (titleEl) titleEl.textContent = name || 'this expense';
  if (confirmBtn) {
    confirmBtn.onclick = () => {
      document.getElementById(formId)?.submit();
    };
  }
  modal.classList.add('open');
}
function closeDeleteModal() {
  document.getElementById('deleteModal')?.classList.remove('open');
}

// Close modal on backdrop click
document.getElementById('deleteModal')?.addEventListener('click', function(e) {
  if (e.target === this) closeDeleteModal();
});

// ----------------------------------------------------------------
// RESET ALL DATA MODAL
// ----------------------------------------------------------------
function openResetModal() {
  const modal = document.getElementById('resetModal');
  const input = document.getElementById('resetConfirmInput');
  const btn   = document.getElementById('resetConfirmBtn');
  if (!modal) return;
  if (input) input.value = '';
  if (btn)   btn.disabled = true;
  modal.classList.add('open');
  setTimeout(() => input?.focus(), 120);
}
function closeResetModal() {
  document.getElementById('resetModal')?.classList.remove('open');
}
document.getElementById('resetConfirmInput')?.addEventListener('input', function() {
  const btn = document.getElementById('resetConfirmBtn');
  if (btn) btn.disabled = this.value.trim() !== 'RESET';
});
document.getElementById('resetModal')?.addEventListener('click', function(e) {
  if (e.target === this) closeResetModal();
});

// ----------------------------------------------------------------
// CATEGORY COLOR PREVIEW (add expense form)
// ----------------------------------------------------------------
function updateCategoryPreview(selectEl) {
  const opt = selectEl.options[selectEl.selectedIndex];
  const color = opt?.dataset.color || '#6366f1';
  selectEl.style.borderLeftColor = color;
  selectEl.style.borderLeftWidth = '3px';
}

document.querySelectorAll('select[data-categoryselect]').forEach(sel => {
  sel.addEventListener('change', () => updateCategoryPreview(sel));
  updateCategoryPreview(sel);
});

// ----------------------------------------------------------------
// BUDGET INLINE EDIT TOGGLE
// ----------------------------------------------------------------
document.querySelectorAll('[data-edit-budget]').forEach(btn => {
  btn.addEventListener('click', () => {
    const targetId = btn.dataset.editBudget;
    const form = document.getElementById(targetId);
    if (form) {
      form.style.display = form.style.display === 'none' ? 'block' : 'none';
    }
  });
});

// ----------------------------------------------------------------
// PROGRESS BAR FILL ON LOAD
// ----------------------------------------------------------------
function animateProgress() {
  document.querySelectorAll('.prog-fill[data-pct]').forEach(bar => {
    const pct = parseFloat(bar.dataset.pct) || 0;
    bar.style.width = '0%';
    setTimeout(() => { bar.style.width = Math.min(pct, 100) + '%'; }, 150);
  });
}

// ----------------------------------------------------------------
// INIT
// ----------------------------------------------------------------
document.addEventListener('DOMContentLoaded', () => {
  initCounters();
  animateProgress();
});
