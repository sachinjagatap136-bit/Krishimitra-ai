/** Module 12: KVK & Agriculture Expert Assistance */

import { apiFetch, escapeHtml } from "../api.js";

export function renderExpertView(container, app) {
  const kvks = app.state.meta?.kvk_directory || [];
  const draft = app.state.expertDraft || {};
  const crops = app.state.meta?.supported_crops || ["Tomato", "Sweet Potato", "Potato", "Rice", "Wheat"];

  container.innerHTML = `
    <div class="grid-2">
      <section class="card">
        <div class="card-head">
          <h3>👨‍🌾 Request KVK Expert Consultation</h3>
          <span class="badge badge-green">Toll-Free KCC: 1800-180-1551</span>
        </div>

        <div class="alert alert-info mb-1">
          When AI confidence is low or crop damage is severe, consult a human agriculture scientist. Requests submitted here are saved to your account history (demo local KVK queue).
        </div>

        <form id="expert-form" class="form-stack">
          <div class="form-grid-2">
            <label>
              <span>Crop *</span>
              <select name="crop_name">
                ${crops
                  .map(
                    (c) =>
                      `<option value="${escapeHtml(c)}" ${draft.crop_name === c ? "selected" : ""}>${escapeHtml(c)}</option>`
                  )
                  .join("")}
                <option value="General">General / Soil Query</option>
              </select>
            </label>
            <label>
              <span>Select KVK Center *</span>
              <select name="kvk_center">
                ${kvks.map((k) => `<option value="${escapeHtml(k.kvk_name)}">${escapeHtml(k.state)} — ${escapeHtml(k.kvk_name)}</option>`).join("")}
              </select>
            </label>
          </div>
          <label>
            <span>Urgency</span>
            <select name="urgency">
              <option value="normal">Normal (Within 24–48 hrs)</option>
              <option value="high">Urgent (Rapidly spreading disease/weather damage)</option>
            </select>
          </label>
          <label>
            <span>Describe Your Crop / Soil Problem *</span>
            <textarea name="issue_summary" rows="4" required placeholder="Describe symptoms, soil pH/EC, or attach your AI scan details...">${escapeHtml(draft.issue_summary || "")}</textarea>
          </label>
          <button type="submit" class="btn btn-primary btn-full">📩 Submit Expert Request</button>
        </form>
        <div id="expert-submit-status" class="mt-1"></div>
      </section>

      <section class="card">
        <div class="card-head">
          <h3>🏛️ Krishi Vigyan Kendra (KVK) Directory</h3>
        </div>
        <div class="alert alert-good mb-1">
          <strong>📞 Kisan Call Centre (All India):</strong> 1800-180-1551 (Free, 22 Indian languages, 6 AM – 10 PM)
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>State / District</th><th>KVK Center</th><th>Phone</th><th>Focus</th></tr></thead>
            <tbody>
              ${kvks
                .map(
                  (k) => `
                  <tr>
                    <td><strong>${escapeHtml(k.state)}</strong><br/><small>${escapeHtml(k.district)}</small></td>
                    <td>${escapeHtml(k.kvk_name)}</td>
                    <td><strong>${escapeHtml(k.phone)}</strong></td>
                    <td style="font-size:0.82rem;">${escapeHtml(k.specialty)}</td>
                  </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>

        <h4 class="mt-2">📋 Your Submitted Expert Requests</h4>
        <div id="expert-history-list" class="mt-1">
          ${renderTickets(app.state.history?.expert_requests || [], Boolean(app.state.farmer))}
        </div>
      </section>
    </div>
  `;

  app.state.expertDraft = null;
  const form = container.querySelector("#expert-form");
  const statusEl = container.querySelector("#expert-submit-status");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!app.state.farmer) {
      app.openAuthModal("login");
      app.showToast("Please sign in (or click Demo Farmer) to submit and track an expert ticket.");
      return;
    }
    statusEl.innerHTML = `<span class="spinner"></span> Submitting...`;
    try {
      const res = await apiFetch("/api/expert/request", {
        method: "POST",
        body: JSON.stringify({
          crop_name: form.crop_name.value,
          kvk_center: form.kvk_center.value,
          urgency: form.urgency.value,
          issue_summary: form.issue_summary.value.trim(),
        }),
      });
      statusEl.innerHTML = `<div class="alert alert-good">${escapeHtml(res.message)}</div>`;
      form.issue_summary.value = "";
      await app.refreshHistoryQuietly();
      container.querySelector("#expert-history-list").innerHTML = renderTickets(
        app.state.history?.expert_requests || [],
        true
      );
    } catch (err) {
      statusEl.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  });
}

function renderTickets(list, signedIn) {
  if (!signedIn) return `<p style="font-size:0.85rem;color:var(--text-muted);">Sign in to view your submitted KVK consultation requests.</p>`;
  if (!list.length) return `<p style="font-size:0.85rem;color:var(--text-muted);">No expert requests submitted yet.</p>`;
  return list
    .map(
      (r) => `
      <div class="kpi-tile mb-1">
        <div style="display:flex;justify-content:space-between;gap:0.5rem;flex-wrap:wrap;">
          <strong>${escapeHtml(r.crop_name)} · ${escapeHtml(r.kvk_center)}</strong>
          <span class="badge badge-blue">${escapeHtml(r.status)}</span>
        </div>
        <p style="font-size:0.84rem;margin:0.35rem 0 0;">${escapeHtml(r.issue_summary)}</p>
      </div>`
    )
    .join("");
}
