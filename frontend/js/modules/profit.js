/** Module 10: Farmer Profit Calculator */

import { apiFetch, escapeHtml, formatINR } from "../api.js";
import { renderExpenseBars } from "../charts.js";

export function renderProfitView(container, app) {
  const crops = app.state.meta?.supported_crops || ["Tomato", "Sweet Potato", "Potato", "Rice", "Wheat"];

  container.innerHTML = `
    <div class="grid-2">
      <section class="card">
        <div class="card-head">
          <h3>💰 Farmer Profit Calculator</h3>
          <span class="badge badge-green">Expenses · Break-Even · Profit</span>
        </div>
        <form id="profit-form" class="form-stack">
          <div class="form-grid-2">
            <label>
              <span>Crop Type *</span>
              <select name="crop_name">
                ${crops.map((c) => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join("")}
              </select>
            </label>
            <label>
              <span>Land Area (Acres) *</span>
              <input type="number" name="land_area_acres" step="0.1" min="0.1" value="2.0" required />
            </label>
          </div>
          <div class="form-grid-2">
            <label>
              <span>Seed / Planting Material Expense (₹)</span>
              <input type="number" name="seed_expense" min="0" value="6500" required />
            </label>
            <label>
              <span>Fertilizer &amp; Manure Expense (₹)</span>
              <input type="number" name="fertilizer_expense" min="0" value="12000" required />
            </label>
          </div>
          <div class="form-grid-3">
            <label>
              <span>Labour Expense (₹)</span>
              <input type="number" name="labour_expense" min="0" value="24000" required />
            </label>
            <label>
              <span>Irrigation &amp; Power (₹)</span>
              <input type="number" name="irrigation_expense" min="0" value="4500" required />
            </label>
            <label>
              <span>Sprays / Transport (₹)</span>
              <input type="number" name="other_expense" min="0" value="9000" required />
            </label>
          </div>
          <div class="form-grid-3">
            <label>
              <span>Expected Production *</span>
              <input type="number" name="expected_production" step="0.5" min="0.5" value="55" required />
            </label>
            <label>
              <span>Unit</span>
              <select name="production_unit">
                <option value="Quintal">Quintals (100 kg)</option>
                <option value="Kg">Kilograms (kg)</option>
                <option value="Ton">Tonnes</option>
              </select>
            </label>
            <label>
              <span>Expected Selling Price (₹/Unit) *</span>
              <input type="number" name="expected_selling_price" min="0" value="2100" required />
            </label>
          </div>

          <button type="submit" class="btn btn-primary btn-full">📊 Calculate Profit &amp; Break-Even</button>
        </form>
      </section>

      <section class="card">
        <div class="card-head"><h3>📈 Financial Summary</h3></div>
        <div id="profit-result-body">
          <div class="alert alert-info">Enter your farm expenses and expected harvest to compute net profit/loss, break-even selling price, and expense breakdown.</div>
        </div>
      </section>
    </div>
  `;

  const form = container.querySelector("#profit-form");
  const resultBody = container.querySelector("#profit-result-body");

  async function calculate() {
    resultBody.innerHTML = `<p><span class="spinner"></span> Calculating...</p>`;
    try {
      const res = await apiFetch("/api/profit/calculate", {
        method: "POST",
        body: JSON.stringify({
          crop_name: form.crop_name.value,
          land_area_acres: Number(form.land_area_acres.value),
          seed_expense: Number(form.seed_expense.value),
          fertilizer_expense: Number(form.fertilizer_expense.value),
          labour_expense: Number(form.labour_expense.value),
          irrigation_expense: Number(form.irrigation_expense.value),
          other_expense: Number(form.other_expense.value),
          expected_production: Number(form.expected_production.value),
          production_unit: form.production_unit.value,
          expected_selling_price: Number(form.expected_selling_price.value),
        }),
      });

      resultBody.innerHTML = `
        <div class="alert ${res.is_profitable ? "alert-good" : "alert-danger"} mb-1">
          <strong>${res.is_profitable ? "✅ Estimated Net Profit:" : "⚠️ Estimated Net Loss:"}</strong>
          <span style="font-size:1.3rem;font-weight:800;margin-left:0.4rem;">${formatINR(res.net_profit)}</span>
          <span class="badge ${res.is_profitable ? "badge-green" : "badge-red"}" style="margin-left:0.5rem;">ROI ${res.roi_pct}%</span>
        </div>

        <div class="grid-3 mb-1">
          <div class="kpi-tile"><div class="kpi-label">Total Expense</div><div class="kpi-val">${formatINR(res.total_expense)}</div></div>
          <div class="kpi-tile"><div class="kpi-label">Gross Revenue</div><div class="kpi-val">${formatINR(res.gross_revenue)}</div></div>
          <div class="kpi-tile"><div class="kpi-label">Break-Even Rate</div><div class="kpi-val">${formatINR(res.break_even_price)}/${escapeHtml(res.production_unit)}</div></div>
        </div>

        <h4>💸 Expense Breakdown</h4>
        ${renderExpenseBars(res.expense_breakdown, res.total_expense)}

        <div class="mt-1">
          <strong>💡 Profit &amp; Cost Tips</strong>
          <ul style="padding-left:1.1rem;font-size:0.88rem;margin-top:0.3rem;">
            ${(res.tips || []).map((t) => `<li>${escapeHtml(t)}</li>`).join("")}
          </ul>
        </div>
        <div class="mt-1">
          <button type="button" id="profit-to-bargain" class="btn btn-soft btn-sm">🤝 Practice Bargaining for Better Price →</button>
        </div>
      `;

      resultBody.querySelector("#profit-to-bargain").addEventListener("click", () => app.navigate("bargaining"));
      if (app.state.farmer) app.refreshHistoryQuietly();
    } catch (err) {
      resultBody.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    calculate();
  });
  calculate();
}
