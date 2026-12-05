/** Module 3: Soil Intelligence & Salinity Detection */

import { apiFetch, escapeHtml } from "../api.js";
import { renderSoilHealthGauge } from "../charts.js";

export function renderSoilView(container, app) {
  container.innerHTML = `
    <div class="grid-2">
      <section class="card">
        <div class="card-head">
          <h3>🧪 Soil Intelligence &amp; Salinity Detection</h3>
          <span class="badge badge-green">pH &amp; EC Analyzer</span>
        </div>
        <form id="soil-form" class="form-stack">
          <div class="form-grid-2">
            <label>
              <span>Soil pH (0 – 14) *</span>
              <input type="number" name="ph" step="0.1" min="0" max="14" value="7.8" required />
            </label>
            <label>
              <span>Electrical Conductivity (EC in dS/m) *</span>
              <input type="number" name="ec_dsm" step="0.1" min="0" max="30" value="2.6" required />
            </label>
          </div>
          <div class="form-grid-2">
            <label>
              <span>Soil Texture</span>
              <select name="soil_texture">
                <option value="loam">Loam (Balanced)</option>
                <option value="clay">Clay / Black Cotton Soil</option>
                <option value="sandy">Sandy / Red Light Soil</option>
              </select>
            </label>
            <label>
              <span>Nitrogen (N) Level</span>
              <select name="nitrogen_status">
                <option value="low">Low</option>
                <option value="medium" selected>Medium</option>
                <option value="high">High</option>
              </select>
            </label>
          </div>
          <div class="form-grid-2">
            <label>
              <span>Phosphorus (P) Level</span>
              <select name="phosphorus_status">
                <option value="low">Low</option>
                <option value="medium" selected>Medium</option>
                <option value="high">High</option>
              </select>
            </label>
            <label>
              <span>Potassium (K) Level</span>
              <select name="potassium_status">
                <option value="low">Low</option>
                <option value="medium" selected>Medium</option>
                <option value="high">High</option>
              </select>
            </label>
          </div>

          <div class="chip-row">
            <button type="button" class="quick-chip soil-preset" data-ph="6.8" data-ec="0.6">Preset: Healthy Soil (pH 6.8, EC 0.6)</button>
            <button type="button" class="quick-chip soil-preset" data-ph="7.9" data-ec="3.4">Preset: Moderate Salt (pH 7.9, EC 3.4)</button>
            <button type="button" class="quick-chip soil-preset" data-ph="8.8" data-ec="5.8">Preset: High Sodic/Saline (pH 8.8, EC 5.8)</button>
          </div>

          <button type="submit" class="btn btn-primary btn-full">🔬 Analyze Soil &amp; Suggest Crops</button>
        </form>
      </section>

      <section class="card" id="soil-result-card">
        <div class="card-head"><h3>📊 Soil Health Report</h3></div>
        <div id="soil-result-body">
          <div class="alert alert-info">
            Enter your Soil Health Card <strong>pH</strong> and <strong>EC (dS/m)</strong> values (or pick a preset) to detect salinity risk, learn how excess salt affects roots, and discover salt-tolerant crops.
          </div>
        </div>
      </section>
    </div>
  `;

  const form = container.querySelector("#soil-form");
  const resultBody = container.querySelector("#soil-result-body");

  container.querySelectorAll(".soil-preset").forEach((btn) => {
    btn.addEventListener("click", () => {
      form.ph.value = btn.dataset.ph;
      form.ec_dsm.value = btn.dataset.ec;
      form.requestSubmit();
    });
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    resultBody.innerHTML = `<p><span class="spinner"></span> Analyzing soil chemistry...</p>`;
    try {
      const payload = {
        ph: Number(form.ph.value),
        ec_dsm: Number(form.ec_dsm.value),
        soil_texture: form.soil_texture.value,
        nitrogen_status: form.nitrogen_status.value,
        phosphorus_status: form.phosphorus_status.value,
        potassium_status: form.potassium_status.value,
      };
      const res = await apiFetch("/api/soil/analyze", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      app.state.latestSoilResult = res;

      resultBody.innerHTML = `
        <div style="display:flex;align-items:center;gap:1rem;flex-wrap:wrap;">
          ${renderSoilHealthGauge(res.health_score, res.salinity_class)}
          <div style="flex:1;min-width:200px;">
            <span class="badge ${res.severity === "low" ? "badge-green" : res.severity === "mild" || res.severity === "moderate" ? "badge-amber" : "badge-red"}">
              ${escapeHtml(res.salinity_class)}
            </span>
            <p class="mt-1"><strong>pH Classification:</strong> ${escapeHtml(res.ph_class)} (${res.ph})</p>
            <p><strong>EC Reading:</strong> ${res.ec_dsm} dS/m | <strong>Texture:</strong> ${escapeHtml(res.soil_texture)}</p>
          </div>
        </div>

        <div class="alert ${res.ec_dsm >= 2.0 ? "alert-warning" : "alert-good"} mt-1">
          <strong>Why Salinity Matters:</strong> ${escapeHtml(res.why_salt_affects)}
        </div>

        <div class="mt-1">
          <strong>🛠️ Recommended Soil Improvement Steps</strong>
          <ul style="padding-left:1.1rem;font-size:0.89rem;">
            ${res.improvement_methods.map((m) => `<li>${escapeHtml(m)}</li>`).join("")}
          </ul>
        </div>

        <div class="grid-2 mt-1">
          <div class="card" style="padding:0.8rem;background:#f0fdf4;">
            <strong>✅ Suitable Crops for Your Soil</strong>
            <ul style="padding-left:1.1rem;font-size:0.85rem;margin-top:0.35rem;">
              ${res.suitable_crops.map((c) => `<li><strong>${escapeHtml(c.crop)}</strong> (up to ${escapeHtml(c.max_ec)}) — ${escapeHtml(c.note)}</li>`).join("")}
            </ul>
          </div>
          <div class="card" style="padding:0.8rem;background:#fff7ed;">
            <strong>🌾 Most Salt-Tolerant Crops</strong>
            <ul style="padding-left:1.1rem;font-size:0.85rem;margin-top:0.35rem;">
              ${res.salt_tolerant_guide.slice(0, 5).map((c) => `<li><strong>${escapeHtml(c.crop)}</strong>: ${escapeHtml(c.max_ec)}</li>`).join("")}
            </ul>
          </div>
        </div>

        ${
          res.avoid_crops?.length
            ? `<div class="alert alert-danger mt-1"><strong>Avoid Planting Until Salt Drops:</strong> ${res.avoid_crops.map((c) => escapeHtml(c.crop)).join(", ")}</div>`
            : ""
        }

        <div class="mt-1">
          <button type="button" id="use-soil-for-fert" class="btn btn-soft btn-sm">🌿 Get Fertilizer Plan for This Soil →</button>
        </div>
      `;

      resultBody.querySelector("#use-soil-for-fert").addEventListener("click", () => app.navigate("fertilizer"));
      if (app.state.farmer) app.refreshHistoryQuietly();
    } catch (err) {
      resultBody.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  });
}
