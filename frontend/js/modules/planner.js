/** Module 8: Smart Crop Planner (Complete 8-Stage Personalized Crop Growth Journey) */

import { apiFetch, escapeHtml } from "../api.js";

export function renderPlannerView(container, app) {
  const crops = app.state.meta?.supported_crops || ["Sweet Potato", "Tomato", "Potato", "Rice", "Wheat"];
  const today = new Date().toISOString().slice(0, 10);

  container.innerHTML = `
    <div class="grid-sidebar">
      <section class="card">
        <div class="card-head">
          <h3>🗓️ Smart Crop Growth Planner</h3>
          <span class="badge badge-green">8-Stage Journey</span>
        </div>
        <div id="planner-output">
          <div class="alert alert-info">
            Choose your crop, sowing date, and land area on the right to generate a personalized, dated 8-stage growing schedule from seed selection to harvest.
          </div>
        </div>
      </section>

      <aside class="card">
        <h4>🌱 Create Personalized Crop Plan</h4>
        <form id="planner-form" class="form-stack mt-1">
          <label>
            <span>Crop *</span>
            <select name="crop_name">
              ${crops.map((c) => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join("")}
            </select>
          </label>
          <label>
            <span>Planned Sowing / Planting Date *</span>
            <input type="date" name="sowing_date" value="${today}" required />
          </label>
          <label>
            <span>Land Area (Acres) *</span>
            <input type="number" name="land_area_acres" step="0.1" min="0.1" value="${app.state.farmer?.land_size_acres || 1.5}" required />
          </label>
          <label>
            <span>Irrigation Method</span>
            <select name="irrigation_type">
              <option value="drip">Drip Irrigation</option>
              <option value="furrow">Furrow / Ridge Irrigation</option>
              <option value="sprinkler">Sprinkler</option>
              <option value="rainfed">Rainfed / Canal</option>
            </select>
          </label>
          <button type="submit" class="btn btn-primary btn-full">📅 Generate 8-Stage Plan</button>
        </form>
      </aside>
    </div>
  `;

  const output = container.querySelector("#planner-output");
  const form = container.querySelector("#planner-form");

  function renderPlan(planData, planId, completedList = []) {
    const completedSet = new Set(completedList);
    output.innerHTML = `
      <div class="alert alert-good mb-1">
        <strong>${escapeHtml(planData.crop_name)}</strong> (${planData.land_area_acres} acres, ${escapeHtml(planData.irrigation_type)}) ·
        Sowing: <strong>${escapeHtml(planData.sowing_date)}</strong> ·
        Expected Harvest (~${planData.duration_days} days): <strong>${escapeHtml(planData.expected_harvest_date)}</strong>
      </div>
      <div class="timeline">
        ${planData.stages
          .map((st) => {
            const isDone = completedSet.has(st.id);
            return `
              <div class="timeline-step ${isDone ? "done" : ""}">
                <div class="step-num">${st.step}</div>
                <div style="flex:1;">
                  <div style="display:flex;justify-content:space-between;gap:0.5rem;flex-wrap:wrap;align-items:center;">
                    <strong>${escapeHtml(st.title)}</strong>
                    <span class="badge badge-blue">${escapeHtml(st.date_window)}</span>
                  </div>
                  <p style="font-size:0.88rem;color:var(--text-muted);margin:0.3rem 0 0.4rem;">${escapeHtml(st.guidance)}</p>
                  <label class="checkbox-row" style="font-size:0.82rem;">
                    <input type="checkbox" class="stage-check" data-id="${escapeHtml(st.id)}" ${isDone ? "checked" : ""} />
                    <span>Mark stage completed</span>
                  </label>
                </div>
              </div>
            `;
          })
          .join("")}
      </div>
    `;

    output.querySelectorAll(".stage-check").forEach((chk) => {
      chk.addEventListener("change", async () => {
        const sid = chk.dataset.id;
        if (chk.checked) completedSet.add(sid);
        else completedSet.delete(sid);
        chk.closest(".timeline-step").classList.toggle("done", chk.checked);
        if (planId && app.state.farmer) {
          try {
            await apiFetch(`/api/planner/${planId}/toggle`, {
              method: "PUT",
              body: JSON.stringify({ completed_stages: [...completedSet] }),
            });
          } catch {
            /* non-fatal */
          }
        }
      });
    });
  }

  // If farmer already has a saved plan in history, display the latest one right away
  const savedPlans = app.state.history?.crop_plans || [];
  if (savedPlans.length) {
    renderPlan(savedPlans[0].plan, savedPlans[0].id, savedPlans[0].completed_stages);
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    output.innerHTML = `<p><span class="spinner"></span> Building personalized crop plan...</p>`;
    try {
      const res = await apiFetch("/api/planner/create", {
        method: "POST",
        body: JSON.stringify({
          crop_name: form.crop_name.value,
          sowing_date: form.sowing_date.value,
          land_area_acres: Number(form.land_area_acres.value),
          irrigation_type: form.irrigation_type.value,
        }),
      });
      renderPlan(res.plan, res.plan_id, res.completed_stages);
      if (app.state.farmer) app.refreshHistoryQuietly();
    } catch (err) {
      output.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  });
}
