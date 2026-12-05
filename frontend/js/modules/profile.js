/** Module 13: Farmer Profile, Farming History & Secure Settings */

import { apiFetch, escapeHtml, formatINR } from "../api.js";

export function renderProfileView(container, app) {
  const farmer = app.state.farmer;
  if (!farmer) {
    container.innerHTML = `
      <div class="card" style="max-width:560px;margin:1.5rem auto;text-align:center;">
        <h3>🪪 Farmer Profile &amp; Secure Farming History</h3>
        <p style="color:var(--text-muted);">
          Sign in or create a free secure farmer account to save your soil tests, crop disease scans, crop plans, profit logs, and bargaining scores.
        </p>
        <div style="display:flex;gap:0.75rem;justify-content:center;flex-wrap:wrap;margin-top:1rem;">
          <button id="prof-signin-btn" class="btn btn-primary">Sign In / Register</button>
          <button id="prof-demo-btn" class="btn btn-soft">🚜 1-Click Demo Farmer</button>
        </div>
      </div>
    `;
    container.querySelector("#prof-signin-btn").addEventListener("click", () => app.openAuthModal("login"));
    container.querySelector("#prof-demo-btn").addEventListener("click", () => app.signInDemo());
    return;
  }

  const h = app.state.history || {};
  const health = app.state.health || {};

  container.innerHTML = `
    <div class="grid-2">
      <section class="card">
        <div class="card-head">
          <div>
            <h3>🪪 Farmer Profile</h3>
            ${farmer.is_demo ? `<span class="badge badge-amber">Demo Farmer Account</span>` : `<span class="badge badge-green">Verified Session</span>`}
          </div>
          <button id="logout-btn" class="btn btn-danger btn-sm">Sign Out</button>
        </div>

        <form id="profile-update-form" class="form-stack">
          <div class="form-grid-2">
            <label>
              <span>Full Name</span>
              <input type="text" name="full_name" value="${escapeHtml(farmer.full_name)}" required />
            </label>
            <label>
              <span>Phone / Farmer ID</span>
              <input type="text" value="${escapeHtml(farmer.phone_or_id)}" disabled />
            </label>
          </div>
          <div class="form-grid-3">
            <label>
              <span>State</span>
              <input type="text" name="state" value="${escapeHtml(farmer.state)}" required />
            </label>
            <label>
              <span>District</span>
              <input type="text" name="district" value="${escapeHtml(farmer.district)}" required />
            </label>
            <label>
              <span>Taluk / Village</span>
              <input type="text" name="village_or_taluk" value="${escapeHtml(farmer.village_or_taluk || "")}" />
            </label>
          </div>
          <div class="form-grid-2">
            <label>
              <span>Land Size (Acres)</span>
              <input type="number" step="0.1" min="0.1" name="land_size_acres" value="${farmer.land_size_acres}" required />
            </label>
            <label>
              <span>Preferred Language</span>
              <select name="preferred_language">
                <option value="en" ${farmer.preferred_language === "en" ? "selected" : ""}>English</option>
                <option value="hi" ${farmer.preferred_language === "hi" ? "selected" : ""}>हिन्दी</option>
                <option value="kn" ${farmer.preferred_language === "kn" ? "selected" : ""}>ಕನ್ನಡ</option>
              </select>
            </label>
          </div>
          <label>
            <span>Primary Crops (comma-separated)</span>
            <input type="text" name="primary_crops" value="${escapeHtml((farmer.primary_crops || []).join(", "))}" />
          </label>

          <div class="privacy-box">
            <label class="checkbox-row">
              <input type="checkbox" name="aadhaar_consent" ${farmer.aadhaar_consent ? "checked" : ""} />
              <span><strong>Optional Aadhaar Last-4 Only:</strong> Privacy-first—full 12-digit Aadhaar numbers are never stored.</span>
            </label>
            <input type="text" name="aadhaar_last4_optional" maxlength="4" value="${escapeHtml(farmer.aadhaar_last4_optional || "")}" placeholder="Leave blank (recommended) or last 4 digits" />
          </div>

          <button type="submit" class="btn btn-primary">💾 Save Profile Changes</button>
        </form>
      </section>

      <section class="card">
        <div class="card-head">
          <h3>🔐 Live AI &amp; Mandi API Integrations (Optional)</h3>
        </div>
        <p style="font-size:0.86rem;color:var(--text-muted);">
          KrishiMitra works out of the box with Open-Meteo live weather and local agronomic engines. Optionally connect your own API keys for deep Gemini Vision/Chat and live data.gov.in Agmarknet prices.
        </p>
        <div class="chip-row mb-1">
          <span class="badge ${health.gemini_configured ? "badge-green" : "badge-amber"}">
            Gemini AI: ${health.gemini_configured ? "Connected" : "Local Engine Active"}
          </span>
          <span class="badge ${health.data_gov_configured ? "badge-green" : "badge-amber"}">
            Agmarknet Live: ${health.data_gov_configured ? "Connected" : "Reference MSP Mode"}
          </span>
        </div>
        <form id="keys-form" class="form-stack">
          <label>
            <span>Gemini API Key (Optional)</span>
            <input type="password" name="gemini_api_key" placeholder="${health.gemini_configured ? "Configured (enter new key to replace)" : "Paste Gemini API key (AIza...)"}" />
          </label>
          <label>
            <span>data.gov.in API Key for Live Agmarknet Prices (Optional)</span>
            <input type="password" name="data_gov_api_key" placeholder="${health.data_gov_configured ? "Configured (enter new key to replace)" : "Paste data.gov.in API key"}" />
          </label>
          <button type="submit" class="btn btn-soft">Apply Runtime API Keys</button>
        </form>

        <hr style="border:none;border-top:1px solid var(--border-light);margin:1rem 0;" />

        <h4>📜 Saved Farming History</h4>
        <div class="grid-2 mt-1" style="font-size:0.84rem;">
          <div class="kpi-tile">
            <strong>🧪 Soil Tests (${(h.soil_tests || []).length})</strong>
            <ul style="padding-left:1rem;margin:0.35rem 0 0;">
              ${(h.soil_tests || []).slice(0, 4).map((s) => `<li>pH ${s.ph}, EC ${s.ec_dsm} (${escapeHtml(s.salinity_class)})</li>`).join("") || "<li>None yet</li>"}
            </ul>
          </div>
          <div class="kpi-tile">
            <strong>🔬 Disease Scans (${(h.disease_scans || []).length})</strong>
            <ul style="padding-left:1rem;margin:0.35rem 0 0;">
              ${(h.disease_scans || []).slice(0, 4).map((d) => `<li>${escapeHtml(d.crop_name)}: ${escapeHtml(d.predicted_disease)} (${d.confidence_pct}%)</li>`).join("") || "<li>None yet</li>"}
            </ul>
          </div>
          <div class="kpi-tile">
            <strong>🤝 Bargaining (${(h.negotiations || []).length})</strong>
            <ul style="padding-left:1rem;margin:0.35rem 0 0;">
              ${(h.negotiations || []).slice(0, 4).map((n) => `<li>${escapeHtml(n.crop_name)}: ${formatINR(n.current_buyer_offer)} ${n.score ? `(${n.score}/100)` : ""}</li>`).join("") || "<li>None yet</li>"}
            </ul>
          </div>
          <div class="kpi-tile">
            <strong>💰 Profit Records (${(h.profit_records || []).length})</strong>
            <ul style="padding-left:1rem;margin:0.35rem 0 0;">
              ${(h.profit_records || []).slice(0, 4).map((p) => `<li>${escapeHtml(p.crop_name)}: Net ${formatINR(p.net_profit)}</li>`).join("") || "<li>None yet</li>"}
            </ul>
          </div>
        </div>
      </section>
    </div>
  `;

  container.querySelector("#logout-btn").addEventListener("click", () => app.logout());

  container.querySelector("#profile-update-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = e.target;
    try {
      const res = await apiFetch("/api/profile", {
        method: "PUT",
        body: JSON.stringify({
          full_name: f.full_name.value.trim(),
          state: f.state.value.trim(),
          district: f.district.value.trim(),
          village_or_taluk: f.village_or_taluk.value.trim(),
          land_size_acres: Number(f.land_size_acres.value),
          preferred_language: f.preferred_language.value,
          primary_crops: f.primary_crops.value.split(",").map((x) => x.trim()).filter(Boolean),
          aadhaar_consent: f.aadhaar_consent.checked,
          aadhaar_last4_optional: f.aadhaar_last4_optional.value.trim(),
        }),
      });
      app.state.farmer = res.farmer;
      app.setLanguage(res.farmer.preferred_language);
      app.updateAuthPill();
      app.showToast("Profile updated securely!");
    } catch (err) {
      app.showToast(err.message);
    }
  });

  container.querySelector("#keys-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = e.target;
    const payload = {};
    if (f.gemini_api_key.value.trim()) payload.gemini_api_key = f.gemini_api_key.value.trim();
    if (f.data_gov_api_key.value.trim()) payload.data_gov_api_key = f.data_gov_api_key.value.trim();
    if (!Object.keys(payload).length) {
      app.showToast("Enter a key first to update.");
      return;
    }
    try {
      const res = await apiFetch("/api/settings/keys", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      app.state.health = { ...(app.state.health || {}), ...res };
      app.showToast("API integration updated!");
      renderProfileView(container, app);
    } catch (err) {
      app.showToast(err.message);
    }
  });
}
