/** Module 6: Mandi Intelligence (Live Agmarknet when key configured, or clearly labelled MSP/Reference Benchmark) */

import { apiFetch, escapeHtml, formatINR } from "../api.js";
import { renderMandiBarChart } from "../charts.js";

export function renderMandiView(container, app) {
  const crops = app.state.meta?.supported_crops || ["Tomato", "Sweet Potato", "Potato", "Rice", "Wheat", "Onion"];
  const defaultState = app.state.farmer?.state || "";

  container.innerHTML = `
    <section class="card mb-2">
      <div class="card-head">
        <h3>📊 Mandi Intelligence</h3>
        <span id="mandi-live-badge" class="badge badge-amber">Checking Source...</span>
      </div>
      <form id="mandi-filter-form" class="form-grid-3" style="align-items:end;">
        <label>
          <span>Select Crop</span>
          <select name="crop">
            ${crops.map((c) => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join("")}
          </select>
        </label>
        <label>
          <span>State / Location Filter (Optional)</span>
          <input type="text" name="state" value="${escapeHtml(defaultState)}" placeholder="e.g. Karnataka, Maharashtra" />
        </label>
        <button type="submit" class="btn btn-primary">🔍 Compare Mandis</button>
      </form>
    </section>

    <div id="mandi-content">
      <div class="card"><span class="spinner"></span> Loading market benchmarks...</div>
    </div>
  `;

  const form = container.querySelector("#mandi-filter-form");
  const content = container.querySelector("#mandi-content");
  const badge = container.querySelector("#mandi-live-badge");

  async function loadMandi() {
    content.innerHTML = `<div class="card"><span class="spinner"></span> Fetching mandi records...</div>`;
    try {
      const qs = new URLSearchParams({ crop: form.crop.value, state: form.state.value.trim() });
      const res = await apiFetch(`/api/mandi?${qs.toString()}`);

      badge.className = `badge ${res.is_live ? "badge-green" : "badge-amber"}`;
      badge.textContent = res.is_live ? "● Live Agmarknet Data" : "Reference MSP / Benchmark (Not Live)";

      content.innerHTML = `
        <div class="alert ${res.is_live ? "alert-good" : "alert-warning"} mb-2">
          <strong>Data Source:</strong> ${escapeHtml(res.source)}<br/>
          <strong>Last Updated:</strong> ${escapeHtml(res.last_updated)}<br/>
          ${res.notice ? `<span style="font-size:0.86rem;">${escapeHtml(res.notice)}</span>` : ""}
        </div>

        <div class="grid-3 mb-2">
          <div class="kpi-tile">
            <div class="kpi-label">GoI MSP Reference</div>
            <div class="kpi-val">${res.msp_2025_26 ? formatINR(res.msp_2025_26) + "/qtl" : "No Fixed MSP"}</div>
            <div style="font-size:0.78rem;color:var(--text-muted);">${escapeHtml(res.msp_note)}</div>
          </div>
          <div class="kpi-tile">
            <div class="kpi-label">Best Modal Price</div>
            <div class="kpi-val">${formatINR(res.recommended_market?.modal || 0)}/qtl</div>
            <div style="font-size:0.78rem;color:var(--text-muted);">${escapeHtml(res.recommended_market?.mandi || "")}</div>
          </div>
          <div class="kpi-tile">
            <div class="kpi-label">Per-Kg Equivalent</div>
            <div class="kpi-val">${formatINR((res.recommended_market?.modal || 0) / 100)}/kg</div>
            <div style="font-size:0.78rem;color:var(--text-muted);">Modal benchmark rate</div>
          </div>
        </div>

        <div class="grid-2">
          <section class="card">
            <div class="card-head"><h4>📍 Mandi Price Comparison (${escapeHtml(res.unit)})</h4></div>
            <div class="table-wrap">
              <table class="data-table">
                <thead><tr><th>Mandi</th><th>State</th><th>Min</th><th>Max</th><th>Modal</th></tr></thead>
                <tbody>
                  ${res.markets
                    .map(
                      (m) => `
                      <tr>
                        <td><strong>${escapeHtml(m.mandi)}</strong></td>
                        <td>${escapeHtml(m.state)}</td>
                        <td>${formatINR(m.min)}</td>
                        <td>${formatINR(m.max)}</td>
                        <td><strong>${formatINR(m.modal)}</strong></td>
                      </tr>`
                    )
                    .join("")}
                </tbody>
              </table>
            </div>
          </section>

          <section class="card">
            <div class="card-head"><h4>📈 Visual Price Spread</h4></div>
            ${renderMandiBarChart(res.markets)}
            <div class="alert alert-good mt-1" style="font-size:0.88rem;">
              <strong>Market Suggestion:</strong> ${escapeHtml(res.recommendation_note)}
            </div>
          </section>
        </div>
      `;
    } catch (err) {
      content.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    loadMandi();
  });
  loadMandi();
}
