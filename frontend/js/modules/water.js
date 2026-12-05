/** Module 11: Smart Water Management */

import { apiFetch, escapeHtml } from "../api.js";

export function renderWaterView(container, app) {
  const crops = app.state.meta?.supported_crops || ["Tomato", "Sweet Potato", "Potato", "Rice", "Wheat"];
  const wx = app.state.latestWeather;
  const soil = app.state.latestSoilResult;

  const defaultRain = wx?.daily?.[0]?.rain_mm ?? 0;
  const defaultTemp = wx?.current?.temperature_c ?? 30;
  const defaultEc = soil?.ec_dsm ?? 0.9;

  container.innerHTML = `
    <div class="grid-2">
      <section class="card">
        <div class="card-head">
          <h3>💧 Smart Water &amp; Irrigation Scheduler</h3>
          <span class="badge badge-blue">Crop + Soil + Weather Synced</span>
        </div>
        <form id="water-form" class="form-stack">
          <div class="form-grid-2">
            <label>
              <span>Crop *</span>
              <select name="crop_name">
                ${crops.map((c) => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join("")}
              </select>
            </label>
            <label>
              <span>Soil Texture</span>
              <select name="soil_texture">
                <option value="loam">Loam</option>
                <option value="sandy">Sandy (Fast Draining)</option>
                <option value="clay">Clay (Holds Moisture)</option>
              </select>
            </label>
          </div>
          <div class="form-grid-2">
            <label>
              <span>Growth Stage</span>
              <select name="growth_stage">
                <option value="vegetative">Early / Vegetative</option>
                <option value="flowering">Flowering (Critical)</option>
                <option value="fruiting">Fruit / Grain Filling (Critical)</option>
                <option value="maturity">Maturity / Pre-Harvest</option>
              </select>
            </label>
            <label>
              <span>Soil Salinity EC (dS/m)</span>
              <input type="number" name="salinity_ec" step="0.1" min="0" value="${defaultEc}" />
            </label>
          </div>
          <div class="form-grid-2">
            <label>
              <span>Recent / Forecast Rain (mm)</span>
              <input type="number" name="recent_rain_mm" step="0.5" min="0" value="${defaultRain}" />
            </label>
            <label>
              <span>Day Temperature (°C)</span>
              <input type="number" name="temp_c" step="0.5" value="${defaultTemp}" />
            </label>
          </div>
          <button type="submit" class="btn btn-primary btn-full">💦 Generate Irrigation Schedule</button>
        </form>
      </section>

      <section class="card">
        <div class="card-head"><h3>🚿 Irrigation Recommendation</h3></div>
        <div id="water-result-body"></div>
      </section>
    </div>
  `;

  const form = container.querySelector("#water-form");
  const resultBody = container.querySelector("#water-result-body");

  async function runWater() {
    resultBody.innerHTML = `<p><span class="spinner"></span> Computing irrigation schedule...</p>`;
    try {
      const res = await apiFetch("/api/water/schedule", {
        method: "POST",
        body: JSON.stringify({
          crop_name: form.crop_name.value,
          soil_texture: form.soil_texture.value,
          growth_stage: form.growth_stage.value,
          recent_rain_mm: Number(form.recent_rain_mm.value),
          temp_c: Number(form.temp_c.value),
          salinity_ec: Number(form.salinity_ec.value),
        }),
      });

      resultBody.innerHTML = `
        <div class="alert alert-good mb-1">
          <strong>Next Irrigation Plan:</strong> ${escapeHtml(res.next_irrigation_advice)}
        </div>
        <div class="grid-2 mb-1">
          <div class="kpi-tile"><div class="kpi-label">Interval</div><div class="kpi-val">Every ${res.recommended_interval_days} days</div></div>
          <div class="kpi-tile"><div class="kpi-label">Best Method</div><div style="font-weight:700;font-size:0.9rem;margin-top:0.3rem;">${escapeHtml(res.recommended_method)}</div></div>
        </div>
        <ul style="padding-left:1.1rem;font-size:0.89rem;">
          <li><strong>Soil:</strong> ${escapeHtml(res.soil_note)}</li>
          <li><strong>Stage:</strong> ${escapeHtml(res.stage_note)}</li>
          <li><strong>Salinity:</strong> ${escapeHtml(res.salinity_note)}</li>
        </ul>
        <h4 class="mt-1">🌿 Water-Saving Techniques</h4>
        <ul style="padding-left:1.1rem;font-size:0.88rem;">
          ${res.water_saving_tips.map((t) => `<li>${escapeHtml(t)}</li>`).join("")}
        </ul>
      `;
    } catch (err) {
      resultBody.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    runWater();
  });
  runWater();
}
