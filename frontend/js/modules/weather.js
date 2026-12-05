/** Module 7: Smart Weather Assistant (Genuine Open-Meteo Live Weather + Farm Advisories) */

import { apiFetch, escapeHtml } from "../api.js";

const WEATHER_ICONS = {
  sunny: "☀️",
  cloudy: "⛅",
  rain: "🌧️",
  storm: "⛈️",
  fog: "🌫️",
};

export function renderWeatherView(container, app) {
  const defaultLoc = app.state.farmer
    ? `${app.state.farmer.district}, ${app.state.farmer.state}`
    : "Mandya, Karnataka";

  container.innerHTML = `
    <section class="card mb-2">
      <div class="card-head">
        <h3>🌦️ Smart Weather Assistant</h3>
        <span id="wx-live-badge" class="badge badge-green">Open-Meteo</span>
      </div>
      <form id="wx-form" class="chat-composer" style="margin-top:0;">
        <input type="text" name="location" value="${escapeHtml(defaultLoc)}" placeholder="Enter your district / town (e.g. Mandya, Nashik, Ludhiana)" required />
        <button type="submit" class="btn btn-primary">Check Forecast</button>
      </form>
    </section>

    <div id="wx-body"><div class="card"><span class="spinner"></span> Fetching weather data...</div></div>
  `;

  const form = container.querySelector("#wx-form");
  const body = container.querySelector("#wx-body");
  const badge = container.querySelector("#wx-live-badge");

  async function loadWeather() {
    body.innerHTML = `<div class="card"><span class="spinner"></span> Loading forecast...</div>`;
    try {
      const res = await apiFetch(`/api/weather?location=${encodeURIComponent(form.location.value.trim())}`);
      app.state.latestWeather = res;

      badge.className = `badge ${res.is_live ? "badge-green" : "badge-amber"}`;
      badge.textContent = res.is_live ? "● Live Weather" : "Offline Sample Weather";

      const cur = res.current;
      body.innerHTML = `
        <div class="alert ${res.is_live ? "alert-good" : "alert-warning"} mb-2">
          <strong>Location:</strong> ${escapeHtml(res.resolved_location)} ·
          <strong>Source:</strong> ${escapeHtml(res.source)} ·
          <strong>Updated:</strong> ${escapeHtml(res.last_updated)}
        </div>

        <div class="grid-4 mb-2">
          <div class="kpi-tile">
            <div class="kpi-label">Temperature</div>
            <div class="kpi-val">${WEATHER_ICONS[cur.icon] || "🌤️"} ${cur.temperature_c}°C</div>
            <div style="font-size:0.8rem;color:var(--text-muted);">${escapeHtml(cur.condition)}</div>
          </div>
          <div class="kpi-tile">
            <div class="kpi-label">Humidity</div>
            <div class="kpi-val">💧 ${cur.humidity_pct}%</div>
            <div style="font-size:0.8rem;color:var(--text-muted);">Fungal risk check</div>
          </div>
          <div class="kpi-tile">
            <div class="kpi-label">Wind Speed</div>
            <div class="kpi-val">💨 ${cur.wind_kmh} km/h</div>
            <div style="font-size:0.8rem;color:var(--text-muted);">Spraying safety</div>
          </div>
          <div class="kpi-tile">
            <div class="kpi-label">Current Rain</div>
            <div class="kpi-val">🌧️ ${cur.rain_mm} mm</div>
            <div style="font-size:0.8rem;color:var(--text-muted);">Precipitation</div>
          </div>
        </div>

        <div class="grid-2 mb-2">
          <section class="card">
            <h4>⚠️ Weather Alerts &amp; Crop Warnings</h4>
            <div class="form-stack mt-1">
              ${(res.alerts || [])
                .map(
                  (a) => `
                  <div class="alert alert-${a.level === "danger" ? "danger" : a.level === "warning" ? "warning" : a.level === "info" ? "info" : "good"}">
                    <strong>${escapeHtml(a.title)}:</strong> ${escapeHtml(a.detail)}
                  </div>`
                )
                .join("")}
            </div>
          </section>

          <section class="card">
            <h4>🚜 Recommended Farming Activities</h4>
            <ul style="padding-left:1.1rem;font-size:0.9rem;margin-top:0.6rem;display:flex;flex-direction:column;gap:0.5rem;">
              ${(res.recommended_activities || []).map((act) => `<li>${escapeHtml(act)}</li>`).join("")}
            </ul>
          </section>
        </div>

        <section class="card">
          <h4>📅 7-Day Farm Forecast</h4>
          <div class="grid-4 mt-1">
            ${(res.daily || [])
              .map(
                (d) => `
                <div class="kpi-tile">
                  <div style="display:flex;justify-content:space-between;font-weight:700;font-size:0.85rem;">
                    <span>${escapeHtml(d.date)}</span>
                    <span>${WEATHER_ICONS[d.icon] || "🌤️"}</span>
                  </div>
                  <div style="font-size:1.05rem;font-weight:800;margin:0.25rem 0;">${d.temp_max_c}° / ${d.temp_min_c}°C</div>
                  <div style="font-size:0.8rem;color:var(--text-muted);">${escapeHtml(d.condition)} · Rain ${d.rain_mm} mm (${d.rain_prob_pct ?? 0}%)</div>
                </div>`
              )
              .join("")}
          </div>
        </section>
      `;
    } catch (err) {
      body.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    loadWeather();
  });
  loadWeather();
}
