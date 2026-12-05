/** Pure SVG visual charts for Mandi Prices, Profit Breakdown, and Soil Health Gauge */

import { escapeHtml, formatINR } from "./api.js";

export function renderMandiBarChart(markets = []) {
  if (!markets.length) return "<p>No market rows to chart.</p>";
  const top = markets.slice(0, 6);
  const maxVal = Math.max(...top.map((m) => Number(m.max || m.modal || 1)), 100);

  return `
    <div class="svg-chart-wrap">
      ${top
        .map((m) => {
          const pctModal = Math.round((Number(m.modal) / maxVal) * 100);
          const pctMin = Math.round((Number(m.min) / maxVal) * 100);
          return `
            <div style="margin-bottom:0.65rem;">
              <div style="display:flex;justify-content:space-between;font-size:0.84rem;font-weight:700;">
                <span>${escapeHtml(m.mandi)}</span>
                <span>Modal ${formatINR(m.modal)} <small style="color:var(--text-muted);font-weight:500;">(${formatINR(m.min)}–${formatINR(m.max)})</small></span>
              </div>
              <div style="height:12px;background:#e5e7eb;border-radius:999px;overflow:hidden;position:relative;margin-top:4px;">
                <div style="position:absolute;left:0;top:0;height:100%;width:${pctModal}%;background:linear-gradient(90deg,#22c55e,#15803d);border-radius:999px;"></div>
                <div style="position:absolute;left:${pctMin}%;top:0;width:3px;height:100%;background:#f59e0b;" title="Min Price"></div>
              </div>
            </div>
          `;
        })
        .join("")}
      <div style="font-size:0.75rem;color:var(--text-muted);">Green bar = Modal price | Amber marker = Minimum price</div>
    </div>
  `;
}

export function renderExpenseBars(breakdown = [], totalExpense = 0) {
  const colors = ["#16a34a", "#0284c7", "#d97706", "#059669", "#7c3aed"];
  const total = Math.max(totalExpense, 1);

  return `
    <div>
      ${breakdown
        .map((item, idx) => {
          const pct = Math.round((Number(item.amount) / total) * 100);
          return `
            <div style="margin-bottom:0.65rem;">
              <div style="display:flex;justify-content:space-between;font-size:0.85rem;font-weight:600;">
                <span>${escapeHtml(item.label)}</span>
                <span>${formatINR(item.amount)} (${pct}%)</span>
              </div>
              <div style="height:10px;background:#eef5f0;border-radius:999px;overflow:hidden;margin-top:3px;">
                <div style="width:${pct}%;height:100%;background:${colors[idx % colors.length]};border-radius:999px;"></div>
              </div>
            </div>
          `;
        })
        .join("")}
    </div>
  `;
}

export function renderSoilHealthGauge(score = 75, label = "Normal") {
  const clamped = Math.max(0, Math.min(100, Number(score)));
  const color = clamped >= 75 ? "#16a34a" : clamped >= 50 ? "#d97706" : "#dc2626";
  const dash = Math.round((clamped / 100) * 157);
  return `
    <div style="text-align:center;">
      <svg viewBox="0 0 140 86" width="175" height="108" aria-label="Soil health score ${clamped}">
        <path d="M 20 72 A 50 50 0 0 1 120 72" fill="none" stroke="#e5e7eb" stroke-width="12" stroke-linecap="round"/>
        <path d="M 20 72 A 50 50 0 0 1 120 72" fill="none" stroke="${color}" stroke-width="12" stroke-linecap="round"
              stroke-dasharray="${dash} 157"/>
        <text x="70" y="60" text-anchor="middle" font-size="22" font-weight="800" fill="#0f3d21">${clamped}</text>
        <text x="70" y="76" text-anchor="middle" font-size="9.5" font-weight="700" fill="${color}">${escapeHtml(label)}</text>
      </svg>
    </div>
  `;
}
