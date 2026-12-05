/** KrishiMitra Main Application Shell, Router, State Store & Dashboard */

import { apiFetch, escapeHtml, formatINR, formatSimpleMarkdown, getToken, setToken } from "./api.js";
import { t } from "./i18n.js";
import { renderBargainingView } from "./modules/bargaining.js";
import { renderChatbotView } from "./modules/chatbot.js";
import { renderDiseaseView } from "./modules/disease.js";
import { renderExpertView } from "./modules/expert.js";
import { renderFertilizerView } from "./modules/fertilizer.js";
import { renderMandiView } from "./modules/mandi.js";
import { renderPlannerView } from "./modules/planner.js";
import { renderProfileView } from "./modules/profile.js";
import { renderProfitView } from "./modules/profit.js";
import { renderSoilView } from "./modules/soil.js";
import { renderWaterView } from "./modules/water.js";
import { renderWeatherView } from "./modules/weather.js";

const VIEW_TITLES = {
  dashboard: ["Farmer Dashboard", "Understand Soil → Grow Healthy → Prevent Disease → Sell Fair"],
  chatbot: ["AI Chatbot & Voice Assistant", "Ask in English, हिन्दी, or ಕನ್ನಡ with voice support"],
  disease: ["AI Crop Disease Detection", "Upload or capture leaf photos for diagnosis & treatment"],
  soil: ["Soil Intelligence & Salinity", "Detect excess salt (EC), pH issues & salt-tolerant crops"],
  fertilizer: ["AI Fertilizer & Organic Manure", "Balanced NPK doses + cow dung manure & vermicompost"],
  bargaining: ["AI Farmer Bargaining Simulator", "Practice countering low buyer offers & boost profits"],
  mandi: ["Mandi Intelligence", "Compare APMC prices & MSP benchmarks across markets"],
  weather: ["Smart Weather Assistant", "Live Open-Meteo forecasts, rain alerts & farm timing"],
  planner: ["Smart Crop Planner", "Complete 8-stage personalized growth schedule"],
  profit: ["Farmer Profit Calculator", "Track expenses, break-even price, revenue & net profit"],
  water: ["Smart Water Management", "Crop, soil & weather-aware irrigation schedules"],
  expert: ["KVK & Expert Assistance", "Connect with Krishi Vigyan Kendra & Kisan Call Centre"],
  profile: ["Farmer Profile & History", "Manage account, privacy settings, API keys & logs"],
};

const app = {
  state: {
    currentView: "dashboard",
    language: localStorage.getItem("krishimitra_lang") || "en",
    farmer: null,
    history: null,
    meta: null,
    health: null,
    latestWeather: null,
    latestMandi: null,
    latestSoilResult: null,
    expertDraft: null,
    activeConversationId: null,
    chatMessages: [
      {
        role: "assistant",
        content:
          "Namaste! 🌱 I am **KrishiMitra**, your AI Smart Farmer Assistant. Ask me about crop diseases, soil salinity, fertilizers, irrigation, or selling prices in English, हिन्दी, or ಕನ್ನಡ.",
      },
    ],
    bargain: null,
  },

  showToast(msg) {
    const box = document.getElementById("toast-box");
    box.textContent = msg;
    box.classList.remove("hidden");
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => box.classList.add("hidden"), 3400);
  },

  setLanguage(lang) {
    this.state.language = ["en", "hi", "kn"].includes(lang) ? lang : "en";
    localStorage.setItem("krishimitra_lang", this.state.language);
    document.getElementById("landing-lang-select").value = this.state.language;
    document.getElementById("app-lang-select").value = this.state.language;
    applyTranslations(this.state.language);
    if (!document.getElementById("app-shell").classList.contains("hidden")) {
      this.renderCurrentView();
    }
  },

  enterDashboard(view = "dashboard") {
    document.getElementById("landing-view").classList.add("hidden");
    document.getElementById("app-shell").classList.remove("hidden");
    this.navigate(view);
  },

  navigate(view) {
    this.state.currentView = VIEW_TITLES[view] ? view : "dashboard";
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.view === this.state.currentView);
    });
    const [title, sub] = VIEW_TITLES[this.state.currentView];
    document.getElementById("topbar-title").textContent = title;
    document.getElementById("topbar-subtitle").textContent = sub;
    closeMobileSidebar();
    this.renderCurrentView();
  },

  renderCurrentView() {
    const container = document.getElementById("main-content");
    const v = this.state.currentView;
    const renderers = {
      dashboard: renderDashboardView,
      chatbot: renderChatbotView,
      disease: renderDiseaseView,
      soil: renderSoilView,
      fertilizer: renderFertilizerView,
      bargaining: renderBargainingView,
      mandi: renderMandiView,
      weather: renderWeatherView,
      planner: renderPlannerView,
      profit: renderProfitView,
      water: renderWaterView,
      expert: renderExpertView,
      profile: renderProfileView,
    };
    (renderers[v] || renderDashboardView)(container, this);
  },

  updateAuthPill() {
    const pill = document.getElementById("auth-pill-btn");
    if (this.state.farmer) {
      const first = this.state.farmer.full_name.split(" ")[0];
      pill.textContent = `👨‍🌾 ${first}`;
      pill.onclick = () => this.navigate("profile");
    } else {
      pill.textContent = "Sign In";
      pill.onclick = () => this.openAuthModal("login");
    }
  },

  openAuthModal(tab = "login") {
    document.getElementById("auth-error").classList.add("hidden");
    document.getElementById("auth-modal").classList.remove("hidden");
    switchAuthTab(tab);
  },

  closeAuthModal() {
    document.getElementById("auth-modal").classList.add("hidden");
  },

  async signInDemo() {
    try {
      const res = await apiFetch("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ demo: true }),
      });
      setToken(res.token);
      await this.loadProfile();
      this.closeAuthModal();
      this.showToast(`Signed in as ${res.farmer.full_name}`);
      this.enterDashboard(this.state.currentView || "dashboard");
    } catch (err) {
      this.showToast(err.message);
    }
  },

  async loadProfile() {
    if (!getToken()) {
      this.state.farmer = null;
      this.state.history = null;
      this.updateAuthPill();
      return;
    }
    try {
      const res = await apiFetch("/api/profile");
      this.state.farmer = res.farmer;
      this.state.history = res.history;
      this.updateAuthPill();
    } catch {
      setToken("");
      this.state.farmer = null;
      this.state.history = null;
      this.updateAuthPill();
    }
  },

  async refreshHistoryQuietly() {
    if (!getToken()) return;
    try {
      const res = await apiFetch("/api/profile");
      this.state.farmer = res.farmer;
      this.state.history = res.history;
    } catch {
      /* ignore */
    }
  },

  logout() {
    setToken("");
    this.state.farmer = null;
    this.state.history = null;
    this.updateAuthPill();
    this.showToast("Signed out.");
    this.navigate("dashboard");
  },
};

function renderDashboardView(container, appInstance) {
  const farmer = appInstance.state.farmer;
  const h = appInstance.state.history || {};
  const wx = appInstance.state.latestWeather;
  const mandi = appInstance.state.latestMandi;

  const quickCards = [
    { view: "bargaining", icon: "🤝", title: "AI Bargaining Simulator", desc: "Practice countering low buyer offers & boost profits" },
    { view: "disease", icon: "🔬", title: "Crop Disease Detection", desc: "Upload/capture leaf photo for instant diagnosis" },
    { view: "soil", icon: "🧪", title: "Soil & Salinity Check", desc: "Analyze pH & EC (dS/m) and get salt-tolerant crops" },
    { view: "fertilizer", icon: "🌿", title: "Fertilizer & Manure", desc: "Organic compost + balanced ICAR nutrient doses" },
    { view: "mandi", icon: "📊", title: "Mandi Intelligence", desc: "Compare APMC prices & verified GoI MSP" },
    { view: "weather", icon: "🌦️", title: "Smart Weather Alerts", desc: "Rain, heat & spray timing via Open-Meteo" },
    { view: "planner", icon: "🗓️", title: "8-Stage Crop Planner", desc: "Dated growing calendar from seed to harvest" },
    { view: "profit", icon: "💰", title: "Profit Calculator", desc: "Expenses, break-even price & net profit breakdown" },
    { view: "water", icon: "💧", title: "Smart Water Scheduler", desc: "Save water with weather & soil-synced irrigation" },
    { view: "expert", icon: "👨‍🌾", title: "KVK Expert Help", desc: "Connect with scientists & Kisan Call Centre" },
  ];

  container.innerHTML = `
    <section class="dash-banner mb-2">
      <div>
        <h2>${farmer ? `Namaste, ${escapeHtml(farmer.full_name)}! 🌾` : "Welcome to KrishiMitra Smart Farm Ecosystem 🌱"}</h2>
        <p>${
          farmer
            ? `${escapeHtml(farmer.district)}, ${escapeHtml(farmer.state)} · ${farmer.land_size_acres} Acres · Crops: ${escapeHtml((farmer.primary_crops || []).join(", "))}`
            : "Sign in or try the Demo Farmer account to save your soil reports, crop plans, and bargaining history."
        }</p>
      </div>
      <div style="display:flex;gap:0.6rem;flex-wrap:wrap;">
        ${
          !farmer
            ? `<button id="dash-demo-btn" class="btn btn-soft">🚜 1-Click Demo Account</button>`
            : `<button id="dash-profile-btn" class="btn btn-soft">🪪 View Profile &amp; History</button>`
        }
        <button id="dash-bargain-btn" class="btn btn-outline" style="background:#fff;">🤝 Practice Bargaining</button>
      </div>
    </section>

    <!-- Live Weather & Market Price Overview -->
    <div class="grid-2 mb-2">
      <section class="card">
        <div class="card-head">
          <h4>🌦️ Weather Overview</h4>
          <button class="btn btn-sm btn-soft" data-nav="weather">Full Forecast →</button>
        </div>
        <div id="dash-weather-box">
          ${wx ? renderDashWeather(wx) : `<span class="spinner"></span> Loading weather for your district...`}
        </div>
      </section>

      <section class="card">
        <div class="card-head">
          <h4>📊 Market Price Overview</h4>
          <button class="btn btn-sm btn-soft" data-nav="mandi">Compare Mandis →</button>
        </div>
        <div id="dash-mandi-box">
          ${mandi ? renderDashMandi(mandi) : `<span class="spinner"></span> Loading market rates...`}
        </div>
      </section>
    </div>

    <!-- Quick Access Feature Cards -->
    <h3 class="mb-1">⚡ Smart Farming Tools</h3>
    <div class="grid-4 mb-2">
      ${quickCards
        .map(
          (c) => `
          <button class="card card-hover quick-feature-card" data-nav="${c.view}">
            <div class="qf-icon">${c.icon}</div>
            <h4>${c.title}</h4>
            <p>${c.desc}</p>
          </button>`
        )
        .join("")}
    </div>

    <!-- Inline Quick AI Chat + Recent History -->
    <div class="grid-2">
      <section class="card">
        <div class="card-head">
          <h4>🤖 Quick AI Assistant</h4>
          <button class="btn btn-sm btn-soft" data-nav="chatbot">Full Voice Chat →</button>
        </div>
        <div id="dash-chat-preview" class="alert alert-good" style="min-height:95px;font-size:0.9rem;">
          ${formatSimpleMarkdown(appInstance.state.chatMessages.slice(-1)[0]?.content || "")}
        </div>
        <form id="dash-chat-form" class="chat-composer">
          <input type="text" id="dash-chat-input" placeholder="Ask a quick farming question..." required />
          <button type="submit" class="btn btn-primary btn-sm">Ask AI</button>
        </form>
      </section>

      <section class="card">
        <div class="card-head">
          <h4>🕘 Recent Conversations &amp; Farming History</h4>
          <button class="btn btn-sm btn-soft" data-nav="profile">All History →</button>
        </div>
        ${
          farmer
            ? `
            <div style="font-size:0.88rem;display:flex;flex-direction:column;gap:0.45rem;">
              <div><strong>💬 Recent Chats:</strong> ${(h.conversations || []).slice(0, 2).map((c) => escapeHtml(c.title)).join(" · ") || "None yet"}</div>
              <div><strong>🧪 Latest Soil Test:</strong> ${h.soil_tests?.[0] ? `pH ${h.soil_tests[0].ph}, EC ${h.soil_tests[0].ec_dsm} dS/m (${escapeHtml(h.soil_tests[0].salinity_class)})` : "No soil tests yet"}</div>
              <div><strong>🔬 Latest Disease Scan:</strong> ${h.disease_scans?.[0] ? `${escapeHtml(h.disease_scans[0].crop_name)} — ${escapeHtml(h.disease_scans[0].predicted_disease)} (${h.disease_scans[0].confidence_pct}%)` : "No scans yet"}</div>
              <div><strong>💰 Latest Profit Log:</strong> ${h.profit_records?.[0] ? `${escapeHtml(h.profit_records[0].crop_name)} — Net ${formatINR(h.profit_records[0].net_profit)}` : "No calculations yet"}</div>
            </div>`
            : `<div class="alert alert-info">Sign in or click <strong>1-Click Demo Account</strong> above to view saved conversations, soil tests, and profit logs.</div>`
        }
      </section>
    </div>
  `;

  container.querySelectorAll("[data-nav]").forEach((el) => {
    el.addEventListener("click", () => appInstance.navigate(el.dataset.nav));
  });

  const demoBtn = container.querySelector("#dash-demo-btn");
  if (demoBtn) demoBtn.addEventListener("click", () => appInstance.signInDemo());
  const profBtn = container.querySelector("#dash-profile-btn");
  if (profBtn) profBtn.addEventListener("click", () => appInstance.navigate("profile"));
  container.querySelector("#dash-bargain-btn").addEventListener("click", () => appInstance.navigate("bargaining"));

  container.querySelector("#dash-chat-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const inp = container.querySelector("#dash-chat-input");
    const q = inp.value.trim();
    if (!q) return;
    inp.value = "";
    const preview = container.querySelector("#dash-chat-preview");
    preview.innerHTML = `<span class="spinner"></span> Thinking...`;
    try {
      const res = await apiFetch("/api/chat", {
        method: "POST",
        body: JSON.stringify({ message: q, language: appInstance.state.language || "en" }),
      });
      appInstance.state.chatMessages.push({ role: "user", content: q }, { role: "assistant", content: res.reply });
      preview.innerHTML = formatSimpleMarkdown(res.reply);
      if (farmer) appInstance.refreshHistoryQuietly();
    } catch (err) {
      preview.textContent = err.message;
    }
  });

  // Load live weather & mandi snippets asynchronously
  if (!wx) {
    const loc = farmer ? `${farmer.district}, ${farmer.state}` : "Mandya, Karnataka";
    apiFetch(`/api/weather?location=${encodeURIComponent(loc)}`)
      .then((data) => {
        appInstance.state.latestWeather = data;
        const box = container.querySelector("#dash-weather-box");
        if (box) box.innerHTML = renderDashWeather(data);
      })
      .catch(() => {});
  }
  if (!mandi) {
    const crop = farmer?.primary_crops?.[0] || "Tomato";
    apiFetch(`/api/mandi?crop=${encodeURIComponent(crop)}&state=${encodeURIComponent(farmer?.state || "")}`)
      .then((data) => {
        appInstance.state.latestMandi = data;
        const box = container.querySelector("#dash-mandi-box");
        if (box) box.innerHTML = renderDashMandi(data);
      })
      .catch(() => {});
  }
}

function renderDashWeather(wx) {
  const c = wx.current;
  return `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:0.75rem;flex-wrap:wrap;">
      <div>
        <div style="font-size:1.55rem;font-weight:800;color:var(--green-900);">${c.temperature_c}°C · ${escapeHtml(c.condition)}</div>
        <div style="font-size:0.84rem;color:var(--text-muted);">${escapeHtml(wx.resolved_location)} · Humidity ${c.humidity_pct}% · Wind ${c.wind_kmh} km/h</div>
      </div>
      <span class="badge ${wx.is_live ? "badge-green" : "badge-amber"}">${wx.is_live ? "● Live Open-Meteo" : "Sample Weather"}</span>
    </div>
    <div class="alert alert-good mt-1" style="font-size:0.85rem;">
      <strong>${escapeHtml(wx.alerts?.[0]?.title || "Farm Advisory")}:</strong> ${escapeHtml(wx.alerts?.[0]?.detail || "")}
    </div>
  `;
}

function renderDashMandi(m) {
  const rec = m.recommended_market || m.markets?.[0];
  return `
    <div style="display:flex;justify-content:space-between;align-items:center;gap:0.75rem;flex-wrap:wrap;">
      <div>
        <div style="font-size:1.45rem;font-weight:800;color:var(--green-900);">${escapeHtml(m.crop_name)}: ${formatINR(rec?.modal || 0)}/qtl</div>
        <div style="font-size:0.84rem;color:var(--text-muted);">${escapeHtml(rec?.mandi || "")} (Range ${formatINR(rec?.min || 0)} – ${formatINR(rec?.max || 0)})</div>
      </div>
      <span class="badge ${m.is_live ? "badge-green" : "badge-amber"}">${m.is_live ? "● Live Agmarknet" : "Reference Benchmark"}</span>
    </div>
    <div style="font-size:0.8rem;color:var(--text-muted);margin-top:0.55rem;">
      Source: ${escapeHtml(m.source)}
    </div>
  `;
}

function applyTranslations(lang) {
  const heroTitle = document.getElementById("hero-title");
  const heroSub = document.getElementById("hero-subtitle");
  if (heroTitle) heroTitle.textContent = t(lang, "hero_title");
  if (heroSub) heroSub.textContent = t(lang, "hero_subtitle");
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t(lang, el.dataset.i18n);
  });
}

function switchAuthTab(tab) {
  const isReg = tab === "register";
  document.getElementById("tab-login").classList.toggle("active", !isReg);
  document.getElementById("tab-register").classList.toggle("active", isReg);
  document.getElementById("login-form").classList.toggle("hidden", isReg);
  document.getElementById("register-form").classList.toggle("hidden", !isReg);
  document.getElementById("auth-error").classList.add("hidden");
}

function closeMobileSidebar() {
  document.getElementById("sidebar").classList.remove("open");
  document.getElementById("sidebar-backdrop").classList.add("hidden");
}

async function init() {
  // Wire landing & navigation events
  document.getElementById("landing-enter-btn").addEventListener("click", () => app.enterDashboard("dashboard"));
  document.getElementById("hero-explore-btn").addEventListener("click", () => app.enterDashboard("dashboard"));
  document.getElementById("landing-login-btn").addEventListener("click", () => app.openAuthModal("login"));
  document.getElementById("hero-demo-btn").addEventListener("click", () => app.signInDemo());
  document.getElementById("modal-demo-btn").addEventListener("click", () => app.signInDemo());

  document.getElementById("landing-lang-select").addEventListener("change", (e) => app.setLanguage(e.target.value));
  document.getElementById("app-lang-select").addEventListener("change", (e) => app.setLanguage(e.target.value));
  document.getElementById("quick-voice-btn").addEventListener("click", () => app.navigate("chatbot"));

  document.getElementById("nav-home-brand").addEventListener("click", () => app.navigate("dashboard"));
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => app.navigate(btn.dataset.view));
  });

  // Mobile sidebar drawer
  document.getElementById("sidebar-open-btn").addEventListener("click", () => {
    document.getElementById("sidebar").classList.add("open");
    document.getElementById("sidebar-backdrop").classList.remove("hidden");
  });
  document.getElementById("sidebar-close-btn").addEventListener("click", closeMobileSidebar);
  document.getElementById("sidebar-backdrop").addEventListener("click", closeMobileSidebar);

  // Auth modal tabs & forms
  document.getElementById("auth-modal-close").addEventListener("click", () => app.closeAuthModal());
  document.getElementById("tab-login").addEventListener("click", () => switchAuthTab("login"));
  document.getElementById("tab-register").addEventListener("click", () => switchAuthTab("register"));

  document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errEl = document.getElementById("auth-error");
    errEl.classList.add("hidden");
    const f = e.target;
    try {
      const res = await apiFetch("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ phone_or_id: f.phone_or_id.value.trim(), password: f.password.value }),
      });
      setToken(res.token);
      await app.loadProfile();
      app.closeAuthModal();
      app.showToast(`Welcome back, ${res.farmer.full_name}!`);
      app.enterDashboard(app.state.currentView || "dashboard");
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    }
  });

  document.getElementById("register-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errEl = document.getElementById("auth-error");
    errEl.classList.add("hidden");
    const f = e.target;
    try {
      const res = await apiFetch("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({
          full_name: f.full_name.value.trim(),
          phone_or_id: f.phone_or_id.value.trim(),
          password: f.password.value,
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
      setToken(res.token);
      await app.loadProfile();
      app.setLanguage(res.farmer.preferred_language);
      app.closeAuthModal();
      app.showToast("Farmer account created securely!");
      app.enterDashboard("dashboard");
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    }
  });

  // Load initial meta, health, and existing session
  app.setLanguage(app.state.language);
  try {
    const [meta, health] = await Promise.all([apiFetch("/api/meta"), apiFetch("/api/health")]);
    app.state.meta = meta;
    app.state.health = health;
  } catch {
    /* non-fatal */
  }
  await app.loadProfile();
  if (app.state.farmer) {
    app.enterDashboard("dashboard");
  }
}

init();
