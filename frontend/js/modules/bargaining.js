/** Module 5: Interactive AI Farmer Bargaining Simulator (Beginner & Advanced Modes + Live AI Coach + Scorecard) */

import { apiFetch, escapeHtml, formatINR } from "../api.js";
import { speakText, startListening } from "../voice.js";

export function renderBargainingView(container, app) {
  const crops = app.state.meta?.supported_crops || ["Tomato", "Sweet Potato", "Potato", "Rice", "Wheat", "Onion"];
  const bState = app.state.bargain || { active: false, sessionId: null, session: null, transcript: [], suggested: [], evaluation: null };
  app.state.bargain = bState;

  if (!bState.active) {
    renderSetup(container, app, crops, bState);
  } else {
    renderArena(container, app, bState);
  }
}

function renderSetup(container, app, crops, bState) {
  container.innerHTML = `
    <div class="grid-2">
      <section class="card">
        <div class="card-head">
          <h3>🤝 AI Farmer Bargaining Simulator</h3>
          <span class="badge badge-green">Unique Skill Trainer</span>
        </div>
        <p style="font-size:0.9rem;color:var(--text-muted);">
          Practice negotiating against a realistic crop buyer before visiting the mandi!
          If you expect <strong>₹5,000</strong> and the buyer starts at <strong>₹3,000</strong>, our AI Coach teaches you how to justify quality, transport costs, and market demand.
        </p>

        <form id="bargain-setup-form" class="form-stack">
          <div class="form-grid-2">
            <label>
              <span>Crop *</span>
              <select name="crop_name">
                ${crops.map((c) => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join("")}
              </select>
            </label>
            <label>
              <span>Quantity *</span>
              <input type="text" name="quantity_label" value="2 Quintals (200 kg)" required />
            </label>
          </div>

          <div class="form-grid-2">
            <label>
              <span>Quality Grade *</span>
              <select name="quality_grade">
                <option value="Grade A (Clean & Sorted)">Grade A (Clean &amp; Sorted)</option>
                <option value="Grade B (Standard Mixed)">Grade B (Standard Mixed)</option>
                <option value="Organic Certified Lot">Organic Certified Lot</option>
              </select>
            </label>
            <label>
              <span>Difficulty Mode *</span>
              <select name="mode">
                <option value="beginner">Beginner (Helpful Buyer &amp; Detailed Hints)</option>
                <option value="advanced">Advanced (Tough Mandi Trader)</option>
              </select>
            </label>
          </div>

          <div class="form-grid-2">
            <label>
              <span>Expected Selling Price (₹) *</span>
              <input type="number" name="expected_price" min="100" step="50" value="5000" required />
            </label>
            <label>
              <span>Production + Transport Cost (₹) *</span>
              <input type="number" name="production_cost" min="0" step="50" value="3200" required />
            </label>
          </div>

          <button type="submit" class="btn btn-primary btn-lg btn-full">🎬 Start Negotiation Practice</button>
        </form>
      </section>

      <section class="card coach-card">
        <h3>🧠 What You Will Learn</h3>
        <ul style="padding-left:1.15rem;font-size:0.92rem;display:flex;flex-direction:column;gap:0.55rem;">
          <li><strong>Price Anchoring:</strong> How to reject a ₹3,000 lowball calmly and anchor near ₹4,800–₹5,000.</li>
          <li><strong>Quality Defense:</strong> Explaining sorting, freshness, and low spoilage so buyers don't unfairly cut rates.</li>
          <li><strong>Cost &amp; Transport Logic:</strong> Showing seed, labour, and mandi transport costs to defend your fair floor.</li>
          <li><strong>Market Demand Leverage:</strong> Citing nearby APMC prices &amp; seasonal demand.</li>
          <li><strong>Live 0–100 Scorecard:</strong> See exactly how many extra ₹ you earned by negotiating!</li>
        </ul>
        <div class="alert alert-good mt-1">
          <strong>Tip:</strong> Works with both typing and 🎙️ Voice Input!
        </div>
      </section>
    </div>
  `;

  container.querySelector("#bargain-setup-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = e.target;
    const btn = f.querySelector("button[type='submit']");
    btn.disabled = true;
    btn.textContent = "Starting Mandi Session...";
    try {
      const res = await apiFetch("/api/bargain/start", {
        method: "POST",
        body: JSON.stringify({
          crop_name: f.crop_name.value,
          quantity_label: f.quantity_label.value,
          quality_grade: f.quality_grade.value,
          mode: f.mode.value,
          expected_price: Number(f.expected_price.value),
          production_cost: Number(f.production_cost.value),
        }),
      });
      bState.active = true;
      bState.sessionId = res.session_id;
      bState.session = res.session;
      bState.transcript = res.transcript;
      bState.suggested = res.suggested_replies || [];
      bState.evaluation = null;
      renderBargainingView(container, app);
    } catch (err) {
      app.showToast(err.message);
      btn.disabled = false;
      btn.textContent = "🎬 Start Negotiation Practice";
    }
  });
}

function renderArena(container, app, bState) {
  const s = bState.session;
  const pct = Math.min(
    100,
    Math.max(5, Math.round((Number(s.current_buyer_offer) / Math.max(1, Number(s.expected_price))) * 100))
  );
  const lastBuyer = [...bState.transcript].reverse().find((m) => m.role === "buyer");

  container.innerHTML = `
    <div class="grid-sidebar">
      <section class="card">
        <div class="card-head">
          <div>
            <h3>🤝 ${escapeHtml(s.crop_name)} · ${escapeHtml(s.quantity_label)}</h3>
            <span class="badge badge-blue">${s.mode === "advanced" ? "Advanced Trader" : "Beginner Mode"}</span>
            <span class="badge badge-green">${escapeHtml(s.quality_grade)}</span>
          </div>
          <div style="display:flex;gap:0.45rem;flex-wrap:wrap;">
            <button id="bargain-finish-btn" class="btn btn-primary btn-sm">🏁 Finish &amp; Get Scorecard</button>
            <button id="bargain-reset-btn" class="btn btn-outline btn-sm">↺ New Scenario</button>
          </div>
        </div>

        <!-- Live Price Progress Meter -->
        <div class="kpi-tile mb-1">
          <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:0.5rem;font-size:0.86rem;">
            <span>Buyer Opening: <strong>${formatINR(s.buyer_opening_offer)}</strong></span>
            <span>Current Offer: <strong style="color:var(--green-700);font-size:1.05rem;">${formatINR(s.current_buyer_offer)}</strong></span>
            <span>Your Target: <strong>${formatINR(s.expected_price)}</strong></span>
          </div>
          <div class="offer-meter-bar">
            <div class="offer-meter-fill" style="width:${pct}%"></div>
          </div>
          <div style="font-size:0.78rem;color:var(--text-muted);">
            Walk-away minimum floor (cost + small margin): <strong>${formatINR(s.walk_away_floor)}</strong> · Gain so far: <strong>+${formatINR(s.current_buyer_offer - s.buyer_opening_offer)}</strong>
          </div>
        </div>

        <div id="bargain-chat" class="chat-window" style="height:340px;">
          ${bState.transcript
            .map(
              (m) => `
              <div class="chat-bubble ${m.role === "farmer" ? "farmer" : "buyer"}">
                <div class="bubble-meta">
                  <span>${m.role === "farmer" ? "👨‍🌾 You (Farmer)" : `🧑‍💼 Mandi Buyer ${m.offer ? `(Offer: ${formatINR(m.offer)})` : ""}`}</span>
                </div>
                <div class="chat-bubble-body">${escapeHtml(m.content)}</div>
              </div>`
            )
            .join("")}
        </div>

        ${
          bState.evaluation
            ? renderScorecardHtml(bState.evaluation)
            : `
          <div class="chip-row">
            ${(bState.suggested || [])
              .map((rep) => `<button type="button" class="quick-chip bargain-chip">${escapeHtml(rep)}</button>`)
              .join("")}
          </div>
          <form id="bargain-turn-form" class="chat-composer">
            <button type="button" id="bargain-mic-btn" class="icon-btn mic-btn" title="Speak counter-offer">🎙️</button>
            <input id="bargain-input" type="text" placeholder="Type your counter-offer & explain quality, cost, or mandi demand..." required />
            <button type="submit" class="btn btn-primary">Counter Offer</button>
          </form>
          <div id="bargain-voice-status" style="font-size:0.8rem;color:var(--text-muted);margin-top:0.4rem;"></div>
        `
        }
      </section>

      <aside class="card coach-card">
        <div class="card-head">
          <h4>🧠 Live AI Bargaining Coach</h4>
          <button id="speak-coach-btn" class="btn btn-sm btn-outline">🔊 Read Tip</button>
        </div>
        <div class="alert alert-good" style="white-space:pre-wrap;font-size:0.89rem;">
          ${escapeHtml(lastBuyer?.coach_tip || "Counter confidently with your quality, transport cost, and fair price.")}
        </div>
        <div class="mt-1" style="font-size:0.84rem;color:var(--text-muted);">
          <strong>Checklist for strong replies:</strong>
          <ul style="padding-left:1.1rem;margin-top:0.3rem;">
            <li>Mention <strong>quality/grading</strong> (clean, fresh, sorted)</li>
            <li>Mention <strong>transport &amp; cultivation cost</strong></li>
            <li>Mention <strong>mandi demand / APMC rate</strong></li>
            <li>State an exact <strong>₹ counter price</strong></li>
          </ul>
        </div>
      </aside>
    </div>
  `;

  const chatEl = container.querySelector("#bargain-chat");
  chatEl.scrollTop = chatEl.scrollHeight;

  container.querySelector("#bargain-reset-btn").addEventListener("click", () => {
    app.state.bargain = { active: false, sessionId: null, session: null, transcript: [], suggested: [], evaluation: null };
    renderBargainingView(container, app);
  });

  container.querySelector("#speak-coach-btn").addEventListener("click", () => {
    speakText(lastBuyer?.coach_tip || "", app.state.language || "en", {
      onError: (m) => app.showToast(m),
    });
  });

  container.querySelector("#bargain-finish-btn").addEventListener("click", async () => {
    try {
      const evalRes = await apiFetch("/api/bargain/finish", {
        method: "POST",
        body: JSON.stringify({
          session_id: bState.sessionId,
          session: bState.session,
          transcript: bState.transcript,
        }),
      });
      bState.evaluation = evalRes;
      renderArena(container, app, bState);
      if (app.state.farmer) app.refreshHistoryQuietly();
    } catch (err) {
      app.showToast(err.message);
    }
  });

  const input = container.querySelector("#bargain-input");
  const form = container.querySelector("#bargain-turn-form");
  if (form && input) {
    async function sendTurn(text) {
      const msg = text.trim();
      if (!msg) return;
      input.value = "";
      try {
        const res = await apiFetch("/api/bargain/turn", {
          method: "POST",
          body: JSON.stringify({
            session_id: bState.sessionId,
            session: bState.session,
            transcript: bState.transcript,
            message: msg,
          }),
        });
        bState.session = res.session;
        bState.transcript = res.transcript;
        bState.suggested = [];
        renderArena(container, app, bState);
      } catch (err) {
        app.showToast(err.message);
      }
    }

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      sendTurn(input.value);
    });

    container.querySelectorAll(".bargain-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        input.value = chip.textContent;
        input.focus();
      });
    });

    const micBtn = container.querySelector("#bargain-mic-btn");
    const voiceStatus = container.querySelector("#bargain-voice-status");
    micBtn.addEventListener("click", () => {
      startListening({
        lang: app.state.language || "en",
        allowAudioFallback: Boolean(app.state.health?.gemini_configured),
        onStateChange: (listening) => {
          micBtn.classList.toggle("listening", listening);
          if (listening && voiceStatus) {
            voiceStatus.textContent = "🎙️ Listening for your counter-offer...";
          }
        },
        onResult: (transcript) => {
          input.value = transcript;
          if (voiceStatus) voiceStatus.textContent = "";
          input.focus();
        },
        onError: (errObj) => {
          const msg = typeof errObj === "string" ? errObj : errObj.message;
          if (voiceStatus) voiceStatus.textContent = msg;
          input.focus();
        },
      });
    });
  }
}

function renderScorecardHtml(ev) {
  return `
    <div class="card mt-1" style="background:#f0fdf4;border:1.5px solid #4ade80;">
      <div class="card-head">
        <h4>🏆 Bargaining Skill Evaluation: ${ev.total_score}/100 (${escapeHtml(ev.tier)})</h4>
        <span class="badge badge-green">Earned +${formatINR(ev.money_gained_vs_opening)} vs opening</span>
      </div>
      <div class="grid-3 mb-1">
        <div class="kpi-tile"><div class="kpi-label">Opening Offer</div><div class="kpi-val">${formatINR(ev.opening_offer)}</div></div>
        <div class="kpi-tile"><div class="kpi-label">Final Offer</div><div class="kpi-val">${formatINR(ev.final_offer)}</div></div>
        <div class="kpi-tile"><div class="kpi-label">Target Recovery</div><div class="kpi-val">${ev.recovery_pct}%</div></div>
      </div>
      <div class="chip-row">
        ${Object.entries(ev.breakdown || {})
          .map(([k, v]) => `<span class="badge badge-blue">${escapeHtml(k)}: ${v}/20</span>`)
          .join("")}
      </div>
      <ul style="padding-left:1.1rem;font-size:0.88rem;margin-top:0.6rem;">
        ${(ev.feedback || []).map((f) => `<li>${escapeHtml(f)}</li>`).join("")}
      </ul>
    </div>
  `;
}
