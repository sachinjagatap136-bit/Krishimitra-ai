/** Module 4: AI Fertilizer & Organic Manure Assistant */

import { apiFetch, escapeHtml } from "../api.js";

export function renderFertilizerView(container, app) {
  const crops = app.state.meta?.supported_crops || ["Sweet Potato", "Tomato", "Potato", "Rice", "Wheat"];
  const soil = app.state.latestSoilResult;

  container.innerHTML = `
    <div class="grid-2">
      <section class="card">
        <div class="card-head">
          <h3>🌿 AI Fertilizer &amp; Organic Manure Assistant</h3>
        </div>
        <form id="fert-form" class="form-stack">
          <div class="form-grid-2">
            <label>
              <span>Crop *</span>
              <select name="crop_name">
                ${crops.map((c) => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join("")}
              </select>
            </label>
            <label>
              <span>Land Area (Acres) *</span>
              <input type="number" name="area_acres" step="0.1" min="0.1" value="${app.state.farmer?.land_size_acres || 1.0}" required />
            </label>
          </div>
          <div class="form-grid-3">
            <label>
              <span>Soil pH (Optional)</span>
              <input type="number" name="soil_ph" step="0.1" min="0" max="14" value="${soil ? soil.ph : ""}" placeholder="e.g. 7.2" />
            </label>
            <label>
              <span>Soil EC dS/m (Optional)</span>
              <input type="number" name="soil_ec" step="0.1" min="0" max="30" value="${soil ? soil.ec_dsm : ""}" placeholder="e.g. 1.5" />
            </label>
            <label>
              <span>Nutrient Strategy</span>
              <select name="preference">
                <option value="integrated">Integrated (Organic + NPK)</option>
                <option value="organic">100% Organic Manure</option>
                <option value="chemical">Balanced NPK + FYM Base</option>
              </select>
            </label>
          </div>
          <button type="submit" class="btn btn-primary btn-full">Calculate Fertilizer &amp; Manure Plan</button>
        </form>
      </section>

      <section class="card" id="fert-result-card">
        <div class="card-head"><h3>📋 Recommended Nutrient Schedule</h3></div>
        <div id="fert-result-body">
          <div class="alert alert-info">
            Select your crop and land area to view verified ICAR/SAU baseline doses, organic alternatives (cow dung manure, vermicompost, neem cake), and organic vs chemical comparison.
          </div>
        </div>
      </section>
    </div>
  `;

  const form = container.querySelector("#fert-form");
  const resultBody = container.querySelector("#fert-result-body");

  async function runCalc() {
    resultBody.innerHTML = `<p><span class="spinner"></span> Preparing recommendation...</p>`;
    try {
      const res = await apiFetch("/api/fertilizer/recommend", {
        method: "POST",
        body: JSON.stringify({
          crop_name: form.crop_name.value,
          area_acres: Number(form.area_acres.value),
          soil_ph: form.soil_ph.value === "" ? null : Number(form.soil_ph.value),
          soil_ec: form.soil_ec.value === "" ? null : Number(form.soil_ec.value),
          preference: form.preference.value,
        }),
      });

      resultBody.innerHTML = `
        <div class="alert alert-good mb-1">${escapeHtml(res.strategy_note)}</div>

        ${
          res.soil_adjustments.length
            ? `<div class="alert alert-warning mb-1">
                <strong>Soil Adjustments:</strong>
                <ul style="margin:0.3rem 0 0 1.1rem;">${res.soil_adjustments.map((s) => `<li>${escapeHtml(s)}</li>`).join("")}</ul>
              </div>`
            : ""
        }

        <div class="grid-3 mb-1">
          <div class="kpi-tile"><div class="kpi-label">Total Urea</div><div class="kpi-val">${res.total_chemical_estimate_kg.Urea} kg</div></div>
          <div class="kpi-tile"><div class="kpi-label">Total DAP</div><div class="kpi-val">${res.total_chemical_estimate_kg.DAP} kg</div></div>
          <div class="kpi-tile"><div class="kpi-label">Total MOP (Potash)</div><div class="kpi-val">${res.total_chemical_estimate_kg.MOP} kg</div></div>
        </div>

        <h4>🐄 Recommended Organic Manure &amp; Biofertilizers</h4>
        <ul style="padding-left:1.1rem;font-size:0.89rem;">
          ${res.organic_recommendations.map((o) => `<li>${escapeHtml(o)}</li>`).join("")}
        </ul>

        <h4 class="mt-1">⏱️ When &amp; How Much to Apply (${res.area_acres} acres)</h4>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Stage</th><th>Urea</th><th>DAP</th><th>MOP</th><th>Guidance</th></tr></thead>
            <tbody>
              ${res.chemical_schedule
                .map(
                  (s) => `
                  <tr>
                    <td><strong>${escapeHtml(s.stage)}</strong></td>
                    <td>${s.urea_kg} kg</td>
                    <td>${s.dap_kg} kg</td>
                    <td>${s.mop_kg} kg</td>
                    <td>${escapeHtml(s.note)}</td>
                  </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>

        <p class="mt-1"><strong>Application Method:</strong> ${escapeHtml(res.when_and_how)}</p>

        <h4 class="mt-1">⚖️ Organic vs Chemical Fertilizers</h4>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>Factor</th><th>Organic Manure</th><th>Chemical Fertilizer</th></tr></thead>
            <tbody>
              ${res.organic_vs_chemical
                .map(
                  (row) => `
                  <tr>
                    <td><strong>${escapeHtml(row.factor)}</strong></td>
                    <td>${escapeHtml(row.organic)}</td>
                    <td>${escapeHtml(row.chemical)}</td>
                  </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
        <p style="font-size:0.78rem;color:var(--text-muted);margin-top:0.6rem;">ℹ️ ${escapeHtml(res.verification_note)}</p>
      `;
    } catch (err) {
      resultBody.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    runCalc();
  });
  runCalc();
}
